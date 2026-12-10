"""SANDBOX：不是证据

SB7 analysis and the verdict of metrix/sandbox/sb7/OWNER_MESSAGE.md part D (hard-coded here: DAMAGE, LEARN_MIN,
SEED_FACTOR, verdict). Reads the SB7 entries run_sb7.py writes and, read only, SB6's result (its stage-1 models and
N's reference values: SB4's N, copied by run_sb6.py), SB4's result (the thresholds' recomputation, the side-by-side
rows) and E2B's formal F-rep4 records (side by side; DEV records only). Nothing here reads a TEST file (sb4_data's TEST
guard).

The four models: stage-1 end of seeds 101 and 202 (SB6 DIET-s1-<seed>, measured at its stop) and stage-2 end of seeds
101 and 202 (SB7 DIET-<seed>). Their rulers (sb6_analysis.model_values): Acq1, Acq2 (E2B's full DEV evaluation),
D1-diff (delta NLL against N's DEV units), the drops N - model of D2' (method 4), GSM8K and IFEval loose (N: SB4's
values, exact: 403/700, 169/200, 99/150; the message gives them rounded: 0.5757, 0.845, 0.660).

The verdict (D):
  D2 (learn and keep, per seed): SB6's stage-1 outcome is REACHED or COARSE_JUMP (batch 1 learned to 0.80: a
     COARSE_JUMP had Acq1 >= 0.80 at a coarse check; NEVER does not satisfy it; OWNER_MESSAGE_PATCH.md item 1); the
     stage-2 end's full evaluation has Acq2 >= 0.75 and Acq1 >= 0.75.
  D3 (no damage to the base; stage-1 end and stage-2 end judged separately): for each of D1-diff <= +0.0555, D2' drop
     <= 0.03, GSM8K drop <= 0.05, IFEval loose drop <= 0.06: the mean over the two seeds <= the threshold, and every
     seed <= 2 x the threshold (each its own item).
  D4: every item satisfied -> DIET_PASS; some item not satisfied -> DIET_FAIL (the unsatisfied items and their values
     are listed; missing items are listed too); no item unsatisfied but some item missing (its evaluation cut by the
     time rules, a unit NOT_RUN, the materials' sha256 different from SB6's, SB6's stage-1 model file or the loaded
     model's state_sha256 different from SB6's record, the stage-1 model's scoring (loaded or replayed) different
     from SB6's end-point check) -> INVALID (the missing items listed). A measured value that fails decides DIET_FAIL whatever is missing (no
     missing value can make every item satisfied).
The thresholds of D3's last three items are recomputed from sb4_result.json (the 95% interval of each model's paired
per-item difference from N: half-width / sqrt(2), rounded up to 0.01; F, A and R-T each) and reported; the verdict uses
the message's values (D3: "与消息数值不同时以消息为准").

  python metrix/sandbox/sb7/sb7_analysis.py metrix/sandbox/sb7/results/sb7_result.json
      recomputes the analysis, the intervals and the verdict from the JSON (and SB6's result, whose sha256 must equal
      the recorded one) and compares them with the stored ones (PASS if equal)
"""
import hashlib
import json
import math
import os
import re
import sys
from fractions import Fraction
from pathlib import Path

_HERE = Path(__file__).resolve().parent
for _p in (_HERE.parent / "sb6", _HERE.parent / "sb5"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                      # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb6_analysis as AN6                  # noqa: E402
import sb5_analysis as AN5                  # noqa: E402  (E2B's formal run records, read only)

SD = SDD.SD
REPO = SD.REPO_ROOT
RESULT_JSON, SUMMARY_MD = "sb7_result.json", "sb7_summary.md"
SB4_RESULT = REPO / "metrix" / "sandbox" / "sb4" / "results" / "sb4_result.json"
PASS, FAIL, INVALID = "DIET_PASS", "DIET_FAIL", "INVALID"
MATERIALS_MISMATCH, REPLAY_MISMATCH, CHECKPOINT_MISMATCH = "MATERIALS_MISMATCH", "REPLAY_MISMATCH", "CHECKPOINT_MISMATCH"
FROM_FILE, REGENERATED = "SB6's file", "regenerated"           # the materials' source (OWNER_MESSAGE_PATCH.md 2)
CHECKPOINT, REPLAY = "checkpoint", "replay"                    # the stage-1 model's source (OWNER_MESSAGE_PATCH.md 3)
REACHED, COARSE_JUMP = "REACHED", "COARSE_JUMP"
LEARNED = (REACHED, COARSE_JUMP)              # OWNER_MESSAGE_PATCH.md item 1: stage 1 learned batch 1 to 0.80
LEARNED_TEXT = "REACHED 或 COARSE_JUMP"
SEEDS = (101, 202)
STAGES = (("stage1", "阶段 1 终点（SB6）"), ("stage2", "阶段 2 终点（SB7）"))
# OWNER_MESSAGE.md D2 / D3 (hard-coded)
LEARN_MIN = Fraction(3, 4)
DAMAGE = (("d1_diff", Fraction("0.0555"), "D1-diff（ΔNLL）"), ("d2prime_drop", Fraction(3, 100), "D2' 下降"),
          ("gsm8k_drop", Fraction(5, 100), "GSM8K 下降"), ("ifeval_loose_drop", Fraction(6, 100), "IFEval loose 下降"))
SEED_FACTOR = 2
MESSAGE_N = {"d2prime": "0.5757", "gsm8k": "0.845", "ifeval_loose": "0.660"}
RECOMPUTED = (("d2prime_drop", "d2prime"), ("gsm8k_drop", "gsm8k"), ("ifeval_loose_drop", "ifeval_loose"))
SB4_MODELS = ("F", "A", "R-T")
E2B_REP4 = ("F-rep4-101", "F-rep4-202")
rel, frac, f4 = AN6.rel, AN6.frac, AN6.f4


# ------------------------------------------------------------------------------------------------ the verdict

def _show(v):
    if v is None:
        return "缺失"
    if isinstance(v, str) and re.fullmatch(r"-?\d+(/\d+)?", v):
        v = Fraction(v)
    if isinstance(v, str):
        return v
    if isinstance(v, Fraction):
        return "%s (%.4f)" % (v, float(v))
    return "%+.4f" % v


def verdict(values, outcomes, why=None):
    """OWNER_MESSAGE.md D2-D4 (module docstring). values: {(stage, seed): {acq1, acq2, d1_diff, d2prime_drop,
    gsm8k_drop, ifeval_loose_drop} or None}; outcomes: {seed: SB6's stage-1 outcome or None}; why: {(stage, seed):
    why it is missing}. Returns {"word", "items", "failed", "missing", "listed"}."""
    why = why or {}
    items = []

    def add(rule, text, value, threshold, ok, missing):
        items.append({"rule": rule, "item": text, "value": value, "threshold": threshold, "satisfied": ok,
                      "missing": None if ok is not None else missing})

    for seed in SEEDS:
        o = outcomes.get(seed)
        add("D2", "种子 %d：阶段 1 的结果为 %s" % (seed, LEARNED_TEXT), o, LEARNED_TEXT,
            None if o is None else o in LEARNED,
            why.get(("stage1", seed), "SB6 阶段 1 未训练到停止点"))
        v2 = values.get(("stage2", seed)) or {}
        for k, label in (("acq2", "Acq2"), ("acq1", "Acq1")):
            x = frac(v2.get(k))
            add("D2", "种子 %d：阶段 2 终点全量评测 %s ≥ 0.75" % (seed, label), x, LEARN_MIN,
                None if x is None else x >= LEARN_MIN, why.get(("stage2", seed), "阶段 2 终点的全量评测缺失"))
    for stage, slabel in STAGES:
        for key, thr, label in DAMAGE:
            per = {s: (values.get((stage, s)) or {}).get(key) for s in SEEDS}
            per = {s: (v if key == "d1_diff" or v is None else frac(v)) for s, v in per.items()}
            if key == "d1_diff":            # a float (delta NLL): compared with the threshold as a float
                thr = float(thr)
            gone = [s for s in SEEDS if per[s] is None]
            mean = None if gone else sum(per.values()) / len(SEEDS)
            add("D3", "%s：%s 两种子平均 ≤ %s" % (slabel, label, "+%.4f" % thr if key == "d1_diff" else "%.2f" % thr),
                mean, thr,
                None if mean is None else mean <= thr,
                "; ".join(why.get((stage, s), "种子 %d 的数值缺失" % s) for s in gone))
            for s in SEEDS:
                add("D3", "%s：%s 种子 %d ≤ 2 × 阈值（%s）" % (slabel, label, s, float(SEED_FACTOR * thr)), per[s],
                    SEED_FACTOR * thr, None if per[s] is None else per[s] <= SEED_FACTOR * thr,
                    why.get((stage, s), "种子 %d 的数值缺失" % s))
    failed = [i for i in items if i["satisfied"] is False]
    missing = [i for i in items if i["satisfied"] is None]
    word = FAIL if failed else (INVALID if missing else PASS)
    listed = (["%s = %s" % (i["item"], _show(i["value"])) for i in failed] if failed else
              ["%s（%s）" % (i["item"], i["missing"]) for i in missing])
    return {"word": word, "items": items, "failed": len(failed), "missing": len(missing), "listed": listed,
            "missing_listed": ["%s（%s）" % (i["item"], i["missing"]) for i in missing]}


# ------------------------------------------------------------------------------------------------ the models

def stage2_entries(res):
    return {int(u["name"].rsplit("-", 1)[1]): u for u in res.get("units", [])
            if str(u.get("name", "")).startswith("DIET-") and not u["name"].startswith("DIET-s")}


def stage1_entries(rec6):
    return {int(u["name"].rsplit("-", 1)[1]): u for u in AN6.seed_entries(rec6)}


def materials_unit(res):
    return next((u for u in res.get("units", []) if u.get("name") == "materials"), None)


def _why(entry, what):
    if entry is None:
        return "%s：无记录" % what
    return "%s：%s（%s；已完成：%s）" % (what, entry.get("status"), entry.get("end"),
                                     ", ".join(entry.get("parts_done") or []) or "无")


def models(res, rec6):
    """{(stage, seed): {"name", "entry", "values", "why"}} of the four models."""
    nref = res["n_reference"]
    out = {}
    e1, e2 = stage1_entries(rec6), stage2_entries(res)
    mat = materials_unit(res)
    for seed in SEEDS:
        u1 = e1.get(seed)
        out[("stage1", seed)] = {"name": "DIET-s1-%d" % seed, "source": "SB6", "entry": u1,
                                 "values": AN6.model_values(u1, nref) if u1 else None,
                                 "why": _why(u1, "SB6 DIET-s1-%d" % seed)}
        u2 = e2.get(seed)
        why2 = _why(u2, "SB7 DIET-%d" % seed)
        if mat is not None and mat.get("status") == MATERIALS_MISMATCH:
            why2 = "材料哈希与 SB6 不符（%s）；%s" % (mat.get("end"), why2)
        out[("stage2", seed)] = {"name": "DIET-%d" % seed, "source": "SB7", "entry": u2,
                                 "values": AN6.model_values(u2, nref) if u2 else None, "why": why2}
    return out


def judge(res, rec6):
    ms = models(res, rec6)
    e1 = stage1_entries(rec6)
    outcomes = {}
    for seed in SEEDS:
        u = e1.get(seed) or {}
        outcomes[seed] = u.get("outcome") if "train" in (u.get("parts_done") or []) else None
    return verdict({k: m["values"] for k, m in ms.items()}, outcomes, {k: m["why"] for k, m in ms.items()})


# ------------------------------------------------------------------------------------------------ thresholds

def recompute_thresholds(path=SB4_RESULT):
    """D3: the thresholds of D2', GSM8K, IFEval loose from SB4's intervals (module docstring)."""
    rec = json.loads(path.read_text(encoding="utf-8"))
    if rec.get("smoke") or rec.get("label") != SD.SANDBOX_LABEL:
        raise ValueError("%s is not SB4's A100 result" % rel(path))
    ivs = rec["analysis"]["intervals"]
    msg = {k: "%.2f" % float(t) for k, t, _ in DAMAGE}
    out = {}
    for key, part in RECOMPUTED:
        per = {}
        for m in SB4_MODELS:
            d = ivs[m]["diff"][part]
            half = (d["ci_high"] - d["ci_low"]) / 2
            x = half / math.sqrt(2)
            per[m] = {"ci_low": d["ci_low"], "ci_high": d["ci_high"], "half_width": half, "over_sqrt2": x,
                      "threshold": "%.2f" % (math.ceil(round(x * 100, 9)) / 100)}
        out[key] = {"per_model": per, "message": msg[key],
                    "equal_to_message": [m for m in SB4_MODELS if per[m]["threshold"] == msg[key]]}
    return {"source": "%s analysis.intervals.<F|A|R-T>.diff" % rel(path), "items": out, "used": "message",
            "rule": "half-width of the 95% interval of the paired per-item difference / sqrt(2), rounded up to 0.01"}


# ------------------------------------------------------------------------------------------------ side by side

def sb4_rows(path=SB4_RESULT):
    rec = json.loads(path.read_text(encoding="utf-8"))
    rows = {r["model"]: r for r in rec["analysis"]["rows"]}
    ivs = rec["analysis"]["intervals"]
    out = []
    for m in SB4_MODELS:
        v = rows[m]["values"]
        vals = {k: (v.get(k) if k == "d1_diff" else frac(v.get(k))) for k, _ in AN6.RULERS}
        out.append(("SB4 %s" % m, vals, {"diff": ivs[m]["diff"]}))
    return out


def e2b_rows():
    out = []
    for name in E2B_REP4:
        b = AN5.e2b_run(name)
        vals = {k: None for k, _ in AN6.RULERS}
        vals.update(acq1=b["values"]["acq1"], acq2=b["values"]["acq2"], d1_diff=b["values"]["D1-diff"])
        out.append(("E2B %s（%s）" % (name, b["source"]), vals, None))
    return out


def stage2_row(u):
    s1 = u.get("stage1") or {}
    rep, ck = s1.get("replay") or {}, s1.get("checkpoint") or {}
    cmp = s1.get("compare") or {}
    ec = u.get("end_check") or {}
    return {"name": u.get("name"), "seed": u.get("seed"), "status": u.get("status"), "end": u.get("end"),
            "stage1_source": s1.get("source"), "stage1_step": s1.get("step"),
            "checkpoint": {k: ck.get(k) for k in ("path", "sha256_equal", "state_sha256_equal", "hash_seconds",
                                                  "reload_seconds")} if ck else None,
            "replay_steps_run": rep.get("steps_run") if rep else None,
            "stage1_equal": cmp.get("equal"), "stage1_acq": [frac(cmp.get("acq1")), frac(cmp.get("acq2"))],
            "sb6_acq": [frac(cmp.get("sb6_acq1")), frac(cmp.get("sb6_acq2"))],
            "stage1_differing_facts": cmp.get("differing_facts"),
            "replay_step_seconds": rep.get("step_seconds") if rep else None,
            "a0": frac((u.get("start") or {}).get("a0")), "outcome": u.get("outcome"),
            "switch_step": u.get("switch_step"), "s_star": u.get("s_star"), "stop_step": u.get("stop_step"),
            "steps": u.get("steps_run"),
            "end_check": {k: frac(ec.get(k)) for k in ("acq1", "acq2")} if ec else None,
            "step_seconds": u.get("step_seconds"), "gpu_seconds": u.get("gpu_seconds"),
            "memory_peak_reserved": AN6.peak_reserved(u), "parts_done": u.get("parts_done")}


def analyze(res, rec6):
    ms = models(res, rec6)
    mat = materials_unit(res) or {}
    v = judge(res, rec6)
    return {"verdict": v,
            "models": {"%s-%d" % k: {"name": m["name"], "source": m["source"], "values": m["values"],
                                     "status": (m["entry"] or {}).get("status"), "why": m["why"]}
                       for k, m in ms.items()},
            "materials": {"status": mat.get("status"), "end": mat.get("end"), "source": mat.get("source"),
                          "file": (mat.get("materials") or {}).get("file"),
                          "sha256": (mat.get("materials") or {}).get("sha256"),
                          "sb6": mat.get("sb6_materials"), "gpu_seconds": mat.get("gpu_seconds")},
            "stage2": [stage2_row(u) for _, u in sorted(stage2_entries(res).items())],
            "thresholds": recompute_thresholds(),
            "n": AN6.n_values(res["n_reference"]), "n_message": MESSAGE_N,
            "seconds_by_kind": AN6.seconds_by_kind(res.get("units", []))}


def intervals(res):
    out = {}
    for _, u in sorted(stage2_entries(res).items()):
        if u.get("evaluation") or u.get("d2prime") or u.get("gsm8k"):
            out[u["name"]] = AN6.model_intervals(u, res, ("SB7", u["name"]))
    return out


# ------------------------------------------------------------------------------------------------ outputs

def first_line(word):
    return '{"label": "%s", "verdict": "%s",' % (SD.SANDBOX_LABEL, word)


def result_text(res, an):
    """sb7_result.json: the first line gives the label and the verdict word, the rest is the record."""
    body = {k: v for k, v in res.items() if k not in ("label", "verdict")}
    body["analysis"] = an
    rest = json.dumps(AN6._plain(body), ensure_ascii=False, indent=1)
    text = first_line(an["verdict"]["word"]) + "\n" + rest[1:].lstrip("\n") + "\n"
    json.loads(text)
    return text


def write_atomic(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_outputs(res, rec6, out_dir, note, ivs=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = analyze(res, rec6)
    if ivs is not None:
        an["intervals"] = ivs
    write_atomic(out_dir / RESULT_JSON, result_text(res, an))
    write_atomic(out_dir / SUMMARY_MD, summary_md(res, rec6, an, note))
    return an


def _sat(ok):
    return {True: "是", False: "否", None: "缺失"}[ok]


def summary_md(res, rec6, an, note=None):
    v = an["verdict"]
    L = ["%s · 判定：%s" % (SD.SANDBOX_LABEL, v["word"]), ""]
    if note:
        L += ["**%s**" % note, ""]
    L += ["# SB7 摘要：DIET 阶段 2 与判定", "",
          "依据：metrix/sandbox/sb7/OWNER_MESSAGE.md（C2、D 部分）；判定规则写死在 sb7_analysis.py。只用 TRAIN 与 DEV，不生成、"
          "不读取任何 TEST。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code")),
          "- SB6 的结果：`%s`（sha256 `%s…`，提交 %s，主机 %s，同一主机：%s）" % (
              res["sb6"]["path"], res["sb6"]["sha256"][:16], res["sb6"].get("code_commit"), res["sb6"].get("host"),
              res["sb6"].get("same_host")),
          "- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无"), "",
          "## 判定：%s" % v["word"], ""]
    if v["listed"]:
        L += ["%s：" % ("不满足的项" if v["word"] == FAIL else "缺失的项"), ""] + ["- %s" % x for x in v["listed"]] + [""]
    if v["word"] == FAIL and v["missing_listed"]:
        L += ["另有缺失的项：", ""] + ["- %s" % x for x in v["missing_listed"]] + [""]
    L += ["| 规则 | 项 | 数值 | 阈值 | 满足 |", "|---|---|---|---|---|"]
    for i in v["items"]:
        thr = i["threshold"]
        L.append("| %s | %s | %s | %s | %s |" % (i["rule"], i["item"], _show(i["value"]),
                                                 thr if thr == LEARNED_TEXT else AN6.f4(thr),
                                                 _sat(i["satisfied"]) + ("" if i["missing"] is None else
                                                                         "（%s）" % i["missing"])))
    n = an["n"]
    L += ["", "N 的参照（%s；精确值）：D2' %s，GSM8K %s，IFEval loose %s；消息中的数值：D2' %s，GSM8K %s，IFEval "
          "loose %s。" % (res["n_reference"].get("source"), AN6.fq(n["d2prime"]), AN6.fq(n["gsm8k"]),
                          AN6.fq(n["ifeval_loose"]), MESSAGE_N["d2prime"], MESSAGE_N["gsm8k"],
                          MESSAGE_N["ifeval_loose"]), ""]
    th = an["thresholds"]
    L += ["## D3 后三项阈值的重算（只报告；判定用消息的数值）", "", "来源：%s；规则：%s。" % (th["source"], th["rule"]), "",
          "| 项 | 模型 | 95% 区间 | 半宽 | 半宽 / √2 | 重算阈值 | 消息 |", "|---|---|---|---|---|---|---|"]
    for key, it in th["items"].items():
        for m, p in it["per_model"].items():
            L.append("| %s | SB4 %s | [%+.4f, %+.4f] | %.4f | %.4f | %s | %s |" % (
                key, m, p["ci_low"], p["ci_high"], p["half_width"], p["over_sqrt2"], p["threshold"], it["message"]))
        L.append("| %s | 与消息相同的模型 | %s | | | | |" % (key, ", ".join(it["equal_to_message"]) or "无"))
    mt = an["materials"]
    L += ["", "## 复习材料（C2；修正第 2 项）", "",
          "来源：%s；文件 `%s`；状态 %s；sha256 `%s`；SB6 的 sha256 `%s`；相同：%s；%s" % (
              {FROM_FILE: "SB6 的文件", REGENERATED: "重新生成"}.get(mt["source"], mt["source"]), mt["file"],
              mt["status"], mt["sha256"], (mt["sb6"] or {}).get("sha256"), (mt["sb6"] or {}).get("equal"),
              mt["end"]), "",
          "## DIET 阶段 2（C2；阶段 1 模型的来源：修正第 3 项）", "",
          "| 模型 | 状态 | 阶段 1 模型来源 | 阶段 1 步 | 文件 sha256 / state_sha256 相同 | 阶段 1 打分相同 | 阶段 1 Acq1 / Acq2（SB6） | "
          "a₀ | 结果 | 转细检之后 | s* | 训练步数 | 终点 Acq1 / Acq2 | 每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in an["stage2"]:
        ss, ec = r.get("step_seconds") or {}, r.get("end_check") or {}
        ck = r.get("checkpoint")
        cells = (r["name"], r["status"], r["stage1_source"], r["stage1_step"],
                 "—" if not ck else "%s / %s" % (ck["sha256_equal"], ck["state_sha256_equal"]), r["stage1_equal"],
                 "%s / %s（%s / %s）" % (f4(r["stage1_acq"][0]), f4(r["stage1_acq"][1]), f4(r["sb6_acq"][0]),
                                      f4(r["sb6_acq"][1])), f4(r["a0"]), r["outcome"], r["switch_step"], r["s_star"],
                 r["steps"], "%s / %s" % (f4(ec.get("acq1")), f4(ec.get("acq2"))),
                 "%s / %s" % (f4(ss.get("mean")), f4(ss.get("max"))), "%.0f" % (r["gpu_seconds"] or 0.0),
                 "—" if r["memory_peak_reserved"] is None else "%.1f GB" % (r["memory_peak_reserved"] / 1e9))
        L.append("| " + " | ".join(str(x) for x in cells) + " |")
    for r in an["stage2"]:
        if r["status"] is not None and r["status"] != "DONE":
            L.append("")
            L.append("- %s：%s" % (r["name"], r["end"]))
    nref = res["n_reference"]
    ivs6 = (rec6.get("analysis") or {}).get("intervals") or {}
    ivs7 = an.get("intervals") or {}
    rows = []
    for stage, _ in STAGES:
        for seed in SEEDS:
            m = an["models"]["%s-%d" % (stage, seed)]
            label = "DIET %s 种子 %d（%s）" % ("阶段 1" if stage == "stage1" else "阶段 2", seed, m["source"])
            rows.append((label, m["values"], (ivs6 if stage == "stage1" else ivs7).get(m["name"])))
    side = rows + sb4_rows() + e2b_rows()
    if res.get("smoke"):
        side = rows
    L += ["", "## 四个模型的全部尺子（相对 N；区间为与 N 之差的 95%% 区间）%s" % (
        "" if res.get("smoke") else "，与 SB4 的 F、A、R-T 及 E2B F-rep4 并排"), "",
        "N 的参照：%s。SB4 的模型只有阶段 1 式的训练（批 1）；E2B F-rep4 只有 Acq 与 D1（无 D2'、GSM8K、IFEval）。" % (
            nref.get("source"))]
    L += [""] + AN6.ruler_table([(name, vals) for name, vals, _ in side], nref,
                                {name: iv for name, _, iv in side if iv})
    L += ["", "## 各类操作的 GPU 秒数", "", ", ".join("%s %.1f" % kv for kv in sorted(an["seconds_by_kind"].items()))]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------ command

def read_sb6_recorded(res):
    path = REPO / res["sb6"]["path"] if not Path(res["sb6"]["path"]).is_absolute() else Path(res["sb6"]["path"])
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != res["sb6"]["sha256"]:
        raise SystemExit("REFUSED: %s differs from the SB6 result SB7 read (sha256)" % path)
    return json.loads(raw.decode("utf-8"))


def main(argv=None):
    SD.install_test_guard()
    argv = sys.argv[1:] if argv is None else argv
    print(SD.SANDBOX_LABEL)
    text = Path(argv[0]).read_text(encoding="utf-8")
    res = json.loads(text)
    stored = res.pop("analysis")
    rec6 = read_sb6_recorded(res)
    got = analyze(res, rec6)
    if "intervals" in stored:
        got["intervals"] = intervals(res)
    same = AN6._plain(got) == AN6._plain(stored)
    line1 = text.split("\n", 1)[0] == first_line(stored["verdict"]["word"])
    print("first line: %s" % text.split("\n", 1)[0])
    print("verdict recomputed: %s (stored: %s)" % (got["verdict"]["word"], stored["verdict"]["word"]))
    print("analysis recomputed from %s: %s" % (argv[0], "equal to the stored one" if same else "DIFFERENT"))
    ok = same and line1
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
