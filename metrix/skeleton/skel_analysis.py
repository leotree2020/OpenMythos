"""SANDBOX：不是证据

SKEL-1 analysis and the verdict of metrix/skeleton/OWNER_MESSAGE.md part B2 (the rules are fixed here and nowhere
else), from SB16's result (DIRECT = E2B's F-rep4, all parameters trained; seeds 101 and 202; read only) and the
units run_skel.py writes (MODULE = the same recipe with only the LoRA module trained; seeds 101 and 202).

The values (per seed; sb6_analysis.model_values, relative to SB4's N -- the n_reference of both records):
  Acq1, Acq2          the full DEV evaluation of the end point (N with the module hung on; exact fractions);
  D1-diff             delta NLL against N's DEV units (a float);
  D2' drop            N's accuracy - the model's (method 4 plain, the 700 D2 DEV items; exact);
  GSM8K drop          N's accuracy - the model's (SB4's 200 train rows; exact);
  IFEval loose drop   N's accuracy - the model's (SB4's 150 prompts; exact).
A DIRECT seed counts only if SB16's replay reproduced E2B's end-point check (compare.equal). A MODULE seed counts
only if its unit is DONE (trained to its end, the module saved, reloaded and measured; an A1 check that failed on
the real model makes the unit A1_MISMATCH: missing). Every mean is the mean of the two seeds; a mean with a missing
seed is missing.

B2, the rules:
  learned   every MODULE seed has end-point Acq1 >= 0.75 and Acq2 >= 0.75;
  dR, dA    dR = mean MODULE Acq1 - mean DIRECT Acq1 >= -0.05; dA = mean MODULE Acq2 - mean DIRECT Acq2 >= -0.05;
  rulers    per ruler (D1-diff, D2' drop, GSM8K drop, IFEval loose drop; SB17's noise lines 0.0555, 0.03, 0.05,
            0.06; sb17_analysis.DAMAGE and its reading()):
              mean DIRECT damage - mean MODULE damage > line  -> "模块 更轻" (LIGHTER)
              mean MODULE damage - mean DIRECT damage > line  -> "模块 更重" (HEAVIER)
              otherwise (a difference exactly on the line included) -> "相当" (SAME).
  the word  INVALID     if any item is missing (the evaluation was not finished; the missing items are listed, and
                        the measured items that already fail are listed beside them);
            MODULE_OK   otherwise, if learned, dR >= -0.05, dA >= -0.05 and no ruler is HEAVIER;
            MODULE_GAP  otherwise; the failing items (the gap) are listed.
  On the lines: Acq = 0.75 is learned; dR = -0.05 or dA = -0.05 passes; a damage difference equal to the line is SAME.
The first line of skel_result.json is '{"label": "SANDBOX：不是证据", "verdict": "<word>",' and the first line of
skel_summary.md is 'SANDBOX：不是证据 · 判定：<word>'.

  python metrix/skeleton/skel_analysis.py metrix/skeleton/results/skel_result.json
      recomputes the verdict, the analysis and the intervals from the JSON and SB16's result and compares them with
      the stored ones (PASS if equal and the first line gives the stored word)
  python metrix/skeleton/skel_analysis.py --merge FILE FILE [...]
      one result from the results of several runs of run_skel.py (--only 101 and --only 202, or a run that was cut
      and a later --only run): see merge(). Written to results/merged/ (never overwritten)
"""
import hashlib
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SANDBOX = _HERE.parent / "sandbox"
for _p in (_HERE, _SANDBOX / "sb17", _SANDBOX / "sb16", _SANDBOX / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                      # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb6_analysis as AN6                  # noqa: E402
import sb16_analysis as AN16                # noqa: E402
import sb17_analysis as AN17                # noqa: E402  (the noise lines and the reading of SB17)

SD = SDD.SD
REPO = SD.REPO_ROOT
RESULT_JSON, SUMMARY_MD = "skel_result.json", "skel_summary.md"
SEEDS = (101, 202)
DONE = "DONE"
F = Fraction
frac, f4 = AN6.frac, AN6.f4

# ---- part B2, fixed
OK, GAP, INVALID = "MODULE_OK", "MODULE_GAP", "INVALID"
WORDS = (OK, GAP, INVALID)
LEARN_MIN = F(3, 4)
ACQ_MARGIN = F(1, 20)
DAMAGE = AN17.DAMAGE                        # SB17's rulers and noise lines: 0.0555, 0.03, 0.05, 0.06
LIGHTER, HEAVIER, SAME = "模块 更轻", "模块 更重", "相当"
_READ = {AN17.LIGHTER: LIGHTER, AN17.HEAVIER: HEAVIER, AN17.SAME: SAME}
VALUE_KEYS = ("acq1", "acq2") + tuple(k for k, _, _ in DAMAGE)

if [(k, str(v)) for k, v, _ in DAMAGE] != [("d1_diff", "111/2000"), ("d2prime_drop", "3/100"),
                                             ("gsm8k_drop", "1/20"), ("ifeval_loose_drop", "3/50")]:
    raise RuntimeError("SB17's noise lines are not 0.0555, 0.03, 0.05, 0.06")


# ------------------------------------------------------------------------------------------------ the verdict

def _val(values, key):
    v = (values or {}).get(key)
    if v is None:
        return None
    return float(v) if key == "d1_diff" else frac(v)


def _mean(per_seed, key):
    xs = [_val(per_seed.get(s), key) for s in SEEDS]
    return None if any(x is None for x in xs) else sum(xs) / len(SEEDS)


def _gone(name, per_seed, key, why):
    return ["%s 种子 %d：%s" % (name, s, why.get((name, s)) or "该项数值缺失") for s in SEEDS
            if _val(per_seed.get(s), key) is None]


def reading(direct_mean, module_mean, line):
    """LIGHTER / HEAVIER / SAME from the two mean damages and the noise line: SB17's reading (strict '>')."""
    return _READ[AN17.reading(direct_mean, module_mean, line)]


def _show(v):
    if v is None:
        return "缺失"
    if isinstance(v, str):
        try:
            v = Fraction(v)
        except ValueError:
            return v
    if isinstance(v, Fraction):
        return "%s (%+.4f)" % (v, float(v))
    return "%+.4f" % v


def verdict(direct, module, why=None):
    """OWNER_MESSAGE.md B2 (module docstring). direct, module: {seed: {acq1, acq2, d1_diff, d2prime_drop,
    gsm8k_drop, ifeval_loose_drop} or None} (a value None: missing); why: {("DIRECT" | "MODULE", seed): why its
    values are missing}. Returns {"word", "items", "learned", "dR", "dA", "readings", "gaps", "missing",
    "missing_listed", "listed"}."""
    why = why or {}
    items = []

    def add(rule, text, value, line, read, missing=None, **more):
        items.append(dict({"rule": rule, "item": text, "value": value, "line": line, "reading": read,
                           "missing": None if read is not None else "; ".join(missing or ["缺失"])}, **more))

    flags = []
    for s in SEEDS:
        for key, label in (("acq1", "Acq1"), ("acq2", "Acq2")):
            x = _val(module.get(s), key)
            ok = None if x is None else x >= LEARN_MIN
            flags.append(ok)
            add("学会", "模块 种子 %d 终点 %s ≥ 0.75" % (s, label), x, LEARN_MIN,
                None if ok is None else ("成立" if ok else "不成立"),
                _gone("MODULE", {s: module.get(s)}, key, why) if ok is None else None, passed=ok)
    learned = False if False in flags else (None if None in flags else True)
    deltas = {}
    for name, key, label in (("dR", "acq1", "Acq1"), ("dA", "acq2", "Acq2")):
        c, d = _mean(module, key), _mean(direct, key)
        delta = None if c is None or d is None else c - d
        deltas[name] = delta
        ok = None if delta is None else delta >= -ACQ_MARGIN
        add("记忆", "Δ%s = 模块的 %s − DIRECT 的 %s（两种子平均）" % (name[1], label, label), delta, -ACQ_MARGIN,
            None if ok is None else ("≥ −0.05" if ok else "< −0.05"),
            _gone("MODULE", module, key, why) + _gone("DIRECT", direct, key, why), module_mean=c, direct_mean=d,
            passed=ok)
    readings = {}
    for key, line, label in DAMAGE:
        c, d = _mean(module, key), _mean(direct, key)
        ln = float(line) if key == "d1_diff" else line
        read = None if c is None or d is None else reading(d, c, ln)
        readings[key] = read
        add("损伤", "%s：DIRECT 的损伤 − 模块的损伤（两种子平均）" % label, None if read is None else d - c, ln, read,
            _gone("MODULE", module, key, why) + _gone("DIRECT", direct, key, why), module_mean=c, direct_mean=d,
            passed=None if read is None else read != HEAVIER)
    gaps = ["%s：%s（%s）" % (i["item"], _show(i["value"]), i["reading"]) for i in items if i["passed"] is False]
    missing = [i for i in items if i["reading"] is None]
    missing_listed = ["%s（%s）" % (i["item"], i["missing"]) for i in missing]
    word = INVALID if missing else (GAP if gaps else OK)
    return {"word": word, "items": items, "learned": learned, "dR": deltas["dR"], "dA": deltas["dA"],
            "readings": readings, "gaps": gaps, "missing": len(missing), "missing_listed": missing_listed,
            "listed": missing_listed + gaps if word == INVALID else gaps}


# ------------------------------------------------------------------------------------------------ the models

def module_entries(res):
    return {int(u["name"].rsplit("-", 1)[1]): u for u in res.get("units", [])
            if str(u.get("name", "")).startswith("MODULE-")}


def _picked(values):
    return None if values is None else {k: values.get(k) for k in VALUE_KEYS}


def models(res, rec16):
    """{(procedure, seed): {"name", "status", "values" (all rulers or None), "why" (None or why it is missing)}}:
    DIRECT from SB16's record (a seed whose replay did not reproduce E2B's end-point check has no values), MODULE
    from this run's units (a unit that is not DONE has no values for the verdict; what it measured stays in
    "measured")."""
    out = {}
    d_units = AN16.seed_entries(rec16)
    f17 = (rec16.get("for_sb17") or {}).get("seeds") or {}
    m_units = module_entries(res)
    for s in SEEDS:
        u = d_units.get(s)
        equal = bool(u) and (u.get("compare") or {}).get("equal") is True
        status = (u or {}).get("status")
        why = None
        if status != DONE or not equal:
            why = (f17.get(str(s)) or {}).get("why") or "SB16 的结果中 DIRECT-%d 不是 DONE（%s）" % (s, status)
        out[("DIRECT", s)] = {"name": "DIRECT-%d" % s, "status": status,
                              "values": AN6.model_values(u, rec16["n_reference"]) if equal and status == DONE
                              else None, "why": why}
        m = m_units.get(s)
        mstatus = (m or {}).get("status")
        measured = AN6.model_values(m, res["n_reference"]) if m and m.get("evaluation") else None
        out[("MODULE", s)] = {"name": "MODULE-%d" % s, "status": mstatus,
                              "values": measured if mstatus == DONE else None, "measured": measured,
                              "why": None if mstatus == DONE else "MODULE-%d：%s（%s）" % (
                                  s, mstatus or "没有这个单元", (m or {}).get("end"))}
    return out


def judge(res, rec16):
    ms = models(res, rec16)
    return verdict({s: _picked(ms[("DIRECT", s)]["values"]) for s in SEEDS},
                   {s: _picked(ms[("MODULE", s)]["values"]) for s in SEEDS},
                   {k: m["why"] for k, m in ms.items() if m["why"]})


def means(ms):
    return {p: {k: _mean({s: ms[(p, s)]["values"] for s in SEEDS}, k) for k in VALUE_KEYS}
            for p in ("DIRECT", "MODULE")}


def trained(u):
    """{"steps", "sentences", "batch1", "batch2", "stage_steps"} over a MODULE unit's stages (the steps run)."""
    out = {"steps": 0, "sentences": 0, "batch1": 0, "batch2": 0, "stage_steps": []}
    for st in u.get("stages") or []:
        sen = st.get("sentences") or {}
        for k in ("steps", "sentences", "batch1", "batch2"):
            out[k] += sen.get(k, 0)
        out["stage_steps"].append(st.get("steps_run"))
    return out


def training(res, rec16):
    """Each procedure's training steps and sentences per seed, and the step ratio MODULE / DIRECT (B1: E1-V1B's LoRA
    took about 1.5 x the steps)."""
    out = {"DIRECT": {}, "MODULE": {}, "step_ratio": {}}
    d_units, m_units = AN16.seed_entries(rec16), module_entries(res)
    for s in SEEDS:
        u, m = d_units.get(s), m_units.get(s)
        out["DIRECT"][str(s)] = dict(AN16.trained(u), stage_steps=[st.get("steps_run") for st in u.get("stages") or
                                                                    []], status=u.get("status")) if u else None
        out["MODULE"][str(s)] = dict(trained(m), status=m.get("status"),
                                     trained_to_end="train" in (m.get("parts_done") or [])) if m else None
        d, x = out["DIRECT"][str(s)], out["MODULE"][str(s)]
        out["step_ratio"][str(s)] = None if not d or not x or not x["trained_to_end"] or not d["steps"] else \
            Fraction(x["steps"], d["steps"])
    return out


def stage_row(st):
    ec = st.get("end_check") or {}
    return {"name": st.get("name"), "number": st.get("number"), "a0": frac((st.get("start") or {}).get("a0")),
            "outcome": st.get("outcome"), "switch_step": st.get("switch_step"), "s_star": st.get("s_star"),
            "stop_step": st.get("stop_step"), "steps": st.get("steps_run"), "s_max": st.get("s_max"),
            "checks": len(st.get("checks") or []),
            "end_check": {k: frac(ec.get(k)) for k in ("acq1", "acq2")} if ec else None,
            "step_seconds": st.get("step_seconds"), "sentences": st.get("sentences")}


def module_row(u):
    f = u.get("module_file") or {}
    return {"name": u.get("name"), "seed": u.get("seed"), "status": u.get("status"), "end": u.get("end"),
            "stages": [stage_row(st) for st in u.get("stages") or []], "a1": u.get("a1"),
            "module_file": {k: f.get(k) for k in ("path", "sha256", "bytes", "module_state_sha256",
                                                  "base_state_sha256")} if f else None,
            "trainable": u.get("trainable"), "gpu_seconds": u.get("gpu_seconds"),
            "memory_peak_reserved": AN6.peak_reserved(u), "parts_done": u.get("parts_done")}


def modes_row(res):
    u = next((x for x in res.get("units", []) if x.get("name") == "MODES"), None)
    if u is None:
        return None
    return {"status": u.get("status"), "end": u.get("end"), "modes": u.get("modes"),
            "gpu_seconds": u.get("gpu_seconds")}


def analyze(res, rec16):
    ms = models(res, rec16)
    return {"verdict": judge(res, rec16),
            "models": {"%s-%d" % k: m for k, m in ms.items()},
            "means": means(ms), "training": training(res, rec16),
            "module": [module_row(u) for _, u in sorted(module_entries(res).items())],
            "modes": modes_row(res),
            "direct_intervals": (rec16.get("analysis") or {}).get("intervals"),
            "n": AN6.n_values(res["n_reference"]),
            "seconds_by_kind": AN6.seconds_by_kind(res.get("units", []))}


def intervals(res):
    out = {}
    for _, u in sorted(module_entries(res).items()):
        if u.get("evaluation") or u.get("d2prime") or u.get("gsm8k"):
            out[u["name"]] = AN6.model_intervals(u, res, ("SKEL", u["name"]))
    return out


# ------------------------------------------------------------------------------------------------ outputs

def first_line(word):
    return '{"label": "%s", "verdict": "%s",' % (SD.SANDBOX_LABEL, word)


def result_text(res, an):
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


def write_outputs(res, rec16, out_dir, note, ivs=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = analyze(res, rec16)
    if ivs is not None:
        an["intervals"] = ivs
    write_atomic(out_dir / RESULT_JSON, result_text(res, an))
    write_atomic(out_dir / SUMMARY_MD, summary_md(res, an, note))
    return an


def _line(i):
    if i["rule"] == "学会":
        return "≥ 0.75"
    if i["rule"] == "记忆":
        return "≥ −0.05"
    return "%s" % (("%.4f" % i["line"]) if isinstance(i["line"], float) else "%.2f" % float(Fraction(i["line"])))


def _tot(t):
    if not t:
        return "—"
    return "%s 步（阶段 %s）；%d 句（批 1 %d / 批 2 %d）" % (
        t["steps"], " + ".join(str(x) for x in t.get("stage_steps") or []), t["sentences"], t["batch1"], t["batch2"])


def _yes(x):
    return {True: "相同", False: "不同", None: "—"}[x]


def summary_md(res, an, note=None):
    v = an["verdict"]
    s16 = res.get("sb16") or {}
    cfg = res.get("module_config") or {}
    L = ["%s · 判定：%s" % (SD.SANDBOX_LABEL, v["word"]), ""]
    if note:
        L += ["**%s**" % note, ""]
    L += ["# SKEL-1 摘要：把 DIRECT 做成可挂上、摘下的模块（LoRA），与全参数版的对照", "",
          "依据：metrix/skeleton/OWNER_MESSAGE.md（A、B 部分）；判定规则写死在 skel_analysis.py。只用 TRAIN 与 DEV"
          "（GSM8K train、IFEval），不生成、不读取任何 TEST。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code")),
          "- 模块：rank %s，alpha %s，作用于每层的 %s（共 %s 个矩阵，%s 个可训练参数）；学习率 %s = %s × F 的 %s"
          "（**未验证的默认值**）；配置文件 sha256 `%s…`" % (
              cfg.get("rank"), cfg.get("alpha"), "、".join(cfg.get("targets") or []), cfg.get("matrices"),
              cfg.get("parameters"), cfg.get("learning_rate"), cfg.get("learning_rate_multiple_of_F"),
              cfg.get("learning_rate_F"), (cfg.get("file_sha256") or "")[:16]),
          "- SB16 的结果（DIRECT，全参数）：`%s`（sha256 `%s…`，提交 %s，主机 %s，设备 %s；与本次设备全名相同：%s）" % (
              s16.get("path"), (s16.get("sha256") or "")[:16], s16.get("code_commit"), s16.get("host"),
              (s16.get("device") or {}).get("name"), s16.get("same_device")),
          "- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无")]
    for mf in res.get("merged_from") or []:
        L.append("- 合并自 `%s`（sha256 `%s…`；提交 %s；GPU %.0f 秒；%s；单元 %s）" % (
            mf["path"], mf["sha256"][:16], mf["code_commit"], mf.get("gpu_seconds") or 0.0, mf["end_reason"],
            "、".join("%s %s" % kv for kv in mf["units"].items())))
    if res.get("only"):
        L.append("- 本次运行只跑种子 %s（--only）：判定需要两个种子，用 skel_analysis.py --merge 合并后得到。" % res["only"])
    L += ["",
          "## 判定：%s" % v["word"], ""]
    if v["gaps"]:
        L += ["不满足的实测项（差距）：", ""] + ["- %s" % x for x in v["gaps"]] + [""]
    if v["missing_listed"]:
        L += ["缺失的项（评测没做完：INVALID）：", ""] + ["- %s" % x for x in v["missing_listed"]] + [""]
    L += ["## 判定表（B2；记忆与损伤为两个种子的平均，相对 SB4 的 N）", "",
          "| 规则 | 项 | 数值 | 模块的平均 | DIRECT 的平均 | 噪声线 / 门槛 | 判读 |", "|---|---|---|---|---|---|---|"]
    for i in v["items"]:
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            i["rule"], i["item"], _show(i["value"]) if i["value"] is not None else "缺失",
            _show(i["module_mean"]) if i.get("module_mean") is not None else "—",
            _show(i["direct_mean"]) if i.get("direct_mean") is not None else "—", _line(i),
            i["reading"] if i["reading"] is not None else "缺失：%s" % i["missing"]))
    L += ["", "损伤的判读（SB17 的噪声线）：DIRECT − 模块 > 噪声线记「模块 更轻」，模块 − DIRECT > 噪声线记「模块 更重」，否则"
          "（含恰在线上）记「相当」。全部满足且没有「更重」为 MODULE_OK；有缺失为 INVALID；其余为 MODULE_GAP。", "",
          "## 训练量（步数比 = 模块 ÷ DIRECT；方向文件 4b 第 3 条：E1-V1B 的 LoRA rank 32 约 1.5 倍）", "",
          "| 做法 | 种子 101 | 种子 202 |", "|---|---|---|"]
    tr = an["training"]
    for p, label in (("DIRECT", "DIRECT（全参数；SB16 重放 E2B 的停止步）"), ("MODULE", "模块（LoRA；E2B 的检查与停止规则）")):
        L.append("| %s | %s | %s |" % (label, _tot(tr[p]["101"]), _tot(tr[p]["202"])))
    L.append("| 步数比 | %s | %s |" % tuple("—" if tr["step_ratio"][str(s)] is None else "%.2f" % float(
        Fraction(tr["step_ratio"][str(s)])) for s in SEEDS))
    L += ["", "## 模块的训练与停止（A2：E2B 的冻结规则）", "",
          "| 阶段 | a₀ | 结果 | 转为逐步检查的粗检步 | s* | 终点步 / 上限 | 检查次数 | 终点检查 Acq1 / Acq2 | 每步秒数均值 / 最大 |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in an["module"]:
        for st in r["stages"]:
            ss, ec = st["step_seconds"] or {}, st["end_check"] or {}
            L.append("| " + " | ".join(str(x) for x in (
                st["name"], f4(st["a0"]), st["outcome"] or "—",
                "—" if st["switch_step"] is None else st["switch_step"], "—" if st["s_star"] is None else st["s_star"],
                "%s / %s" % ("—" if st["stop_step"] is None else st["stop_step"], st["s_max"]), st["checks"],
                "%s / %s" % (f4(ec.get("acq1")), f4(ec.get("acq2"))),
                "—" if not ss.get("n") else "%.4f / %.4f" % (ss["mean"], ss["max"]))) + " |")
    for r in an["module"]:
        if r["status"] != DONE:
            L += ["", "- %s：%s（%s）" % (r["name"], r["status"], r["end"])]
    L += ["", "## 挂与不挂的核对（A1；在本次运行的模型上）", "",
          "| 模块 | N 的 state_sha256：加载时 = 记录 | 挂上后 | 训练后 | 摘下后 | 挂上全零模块时 logits 与 N 逐位 | 摘下后 logits "
          "与 N 逐位 | 从文件重新加载后 logits 与存盘前逐位 | 探针 |", "|---|---|---|---|---|---|---|---|---|"]
    for r in an["module"]:
        a = r.get("a1") or {}
        sh = a.get("base_state_sha256") or {}
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["name"], _yes(sh.get("loaded_equals_record")), _yes(sh.get("attached_equal")),
            _yes(sh.get("trained_equal")), _yes(sh.get("detached_equal")), _yes(a.get("zero_module_logits_equal")),
            _yes(a.get("detached_logits_equal")), _yes(a.get("reloaded_logits_equal")), a.get("probe") or "—"))
    L += ["", "## 模块文件（仓库之外；A3）", "", "| 模块 | 文件 | 字节 | 文件 sha256 | 模块张量 state_sha256 | 训练时 N 的 "
          "state_sha256 |", "|---|---|---|---|---|---|"]
    for r in an["module"]:
        f = r.get("module_file")
        L.append("| %s | `%s` | %s | `%s` | `%s` | `%s` |" % (
            r["name"], f.get("path"), f.get("bytes"), f.get("sha256"), f.get("module_state_sha256"),
            f.get("base_state_sha256")) if f else "| %s | 未保存（%s） | — | — | — | — |" % (r["name"], r["status"]))
    ms = an["models"]
    for s in SEEDS:
        m = ms["DIRECT-%d" % s]
        if m["why"]:
            L += ["", "- %s：%s" % (m["name"], m["why"])]
    nref = res.get("n_reference")
    ivs = dict(an.get("direct_intervals") or {})
    ivs.update(an.get("intervals") or {})
    L += ["", "## 两个种子各自的全部尺子数值与区间（相对 N；区间为与 N 之差的 95% 区间）", "",
          "N 的参照：%s。DIRECT 的数值与区间来自 SB16 的结果。未做完的模块单元列出它已测到的数值（不进入判定）。%s" % (
              nref.get("source"), "冒烟运行中 N 的参照是冒烟模型，数值无意义。" if res.get("smoke") else ""), ""]
    L += AN6.ruler_table([(ms["DIRECT-%d" % s]["name"], ms["DIRECT-%d" % s]["values"]) for s in SEEDS] +
                         [(ms["MODULE-%d" % s]["name"], ms["MODULE-%d" % s]["measured"]) for s in SEEDS], nref, ivs)
    L += ["", "## 两个种子的平均", "", "| 做法 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2' 下降 | GSM8K 下降 | IFEval loose 下降 |",
          "|---|---|---|---|---|---|---|"]
    for p in ("DIRECT", "MODULE"):
        mm = an["means"][p]
        L.append("| %s | " % p + " | ".join(
            "缺失" if mm[k] is None else ("%+.4f" % float(Fraction(mm[k]) if isinstance(mm[k], str) else mm[k])
                                        if k not in ("acq1", "acq2") else f4(mm[k])) for k in VALUE_KEYS) + " |")
    mo = an.get("modes")
    L += ["", "## 三种模式的入口（A4；MODES 单元：mode=base 与 mode=rag 的 DEV-QA，与 E2B 的 N、RAG DEV 记录核对；只报告，"
          "不进入判定）", ""]
    if not mo or not mo.get("modes"):
        L += ["MODES 单元：%s（%s）" % ((mo or {}).get("status") or "没有运行", (mo or {}).get("end"))]
    else:
        L += ["| 模式 | Acq1 | Acq2 | 未读事实准确率 | 参照记录 | 参照的 Acq1 / Acq2 / 未读 | 三个数与逐事实得分是否相同 |",
              "|---|---|---|---|---|---|---|"]
        for name, m in mo["modes"].items():
            sm, ref = m.get("summary") or {}, m.get("reference") or {}
            L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                name, AN6.fq(sm.get("acq1")), AN6.fq(sm.get("acq2")), AN6.fq(sm.get("acc_unread")),
                ref.get("source") or "无（冒烟）", " / ".join(str(ref.get(k)) for k in ("acq1", "acq2", "acc_unread"))
                if ref else "—", "—" if m.get("equal") is None else ("相同" if m["equal"] else "不同（%s 个事实）" %
                                                                    len(m.get("differing_facts") or []))))
        L += ["", "mode=module 由两个 MODULE 单元走通（从模块文件加载、核对 N 的哈希、挂上、四把尺子）。"]
    L += ["", "## 各类操作的 GPU 秒数", "", ", ".join("%s %.1f" % kv for kv in sorted(an["seconds_by_kind"].items()))]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------ command

def read_sb16_recorded(res):
    p = Path(res["sb16"]["path"])
    path = p if p.is_absolute() else REPO / p
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != res["sb16"]["sha256"]:
        raise SystemExit("REFUSED: %s differs from the SB16 result this run read (sha256)" % path)
    return json.loads(raw.decode("utf-8"))


# ------------------------------------------------------------------------------------------------------ merge

MERGED_DIR = "merged"
SAME_KEYS = ("code_sha256", "rulers", "module_config", "plan", "train_data", "frozen_e2b", "model", "mode")
UNIT_NAMES = tuple("MODULE-%d" % s for s in SEEDS) + ("MODES",)


class MergeRefused(Exception):
    """The result files are not parts of one SKEL-1 measurement."""


def merge(parts):
    """One result from several runs' results (run_skel.py --only, or a run that was cut and a later --only run).
    `parts`: [(shown path, sha256 of the file, the result dict)] in the order given. Refused unless all are A100
    results (or all smoke) of the same code (code_sha256), device full name, rulers, module configuration, plan,
    training data, N reference and SB16 result. Per unit name the first DONE unit in the order given is taken; a
    unit DONE in no part is taken from the last part that has it (it stays missing for the verdict). The merged
    result keeps every part's path, sha256, commit, host, GPU seconds, end reason and unit statuses (merged_from)."""
    if len(parts) < 2:
        raise MergeRefused("a merge needs at least two result files")
    first = parts[0][2]
    for shown, _, r in parts:
        if r.get("label") != SD.SANDBOX_LABEL or "module_config" not in r or "merged_from" in r:
            raise MergeRefused("%s is not a result of run_skel.py" % shown)
        if bool(r.get("smoke")) != bool(first.get("smoke")):
            raise MergeRefused("%s: smoke outputs and A100 results are not merged" % shown)
        if (r.get("device") or {}).get("name") != (first.get("device") or {}).get("name"):
            raise MergeRefused("%s ran on %r, %s on %r (the same device full name is required)" % (
                shown, (r.get("device") or {}).get("name"), parts[0][0], (first.get("device") or {}).get("name")))
        if (r.get("sb16") or {}).get("sha256") != (first.get("sb16") or {}).get("sha256"):
            raise MergeRefused("%s read another SB16 result" % shown)
        if AN6._plain((r.get("n_reference") or {}).get("sha256")) != AN6._plain(
                (first.get("n_reference") or {}).get("sha256")) or (r.get("n") or {}).get("state_sha256") != \
                (first.get("n") or {}).get("state_sha256"):
            raise MergeRefused("%s has another N" % shown)
        for k in SAME_KEYS:
            x, y = AN6._plain(r.get(k)), AN6._plain(first.get(k))
            if k == "module_config":            # matrices / parameters are filled in by the first MODULE unit
                x, y = ({a: v for a, v in d.items() if a not in ("matrices", "parameters", "shape")}
                        for d in (x, y))
            if x != y:
                raise MergeRefused("%s differs from %s in %s" % (shown, parts[0][0], k))
    units = []
    for name in UNIT_NAMES:
        have = [(shown, u) for shown, _, r in parts for u in r.get("units", []) if u.get("name") == name]
        if not have:
            continue
        shown, u = next(((s, x) for s, x in have if x.get("status") == DONE), have[-1])
        units.append(dict(u, merged_from=shown))
    out = {k: v for k, v in first.items() if k not in ("units", "analysis", "verdict")}
    cfgs = [r["module_config"] for _, _, r in parts if r["module_config"].get("parameters")]
    out["module_config"] = dict(cfgs[0] if cfgs else first["module_config"])
    out["only"] = None
    out["units"] = units
    out["merged_from"] = [{"path": shown, "sha256": sha, "code_commit": r.get("code_commit"), "host": r.get("host"),
                           "started_utc": r.get("started_utc"), "gpu_seconds": r.get("gpu_seconds"),
                           "end_reason": r.get("end_reason"), "exit_code": r.get("exit_code"), "only": r.get("only"),
                           "units": {u.get("name"): u.get("status") for u in r.get("units", [])}}
                          for shown, sha, r in parts]
    out["gpu_seconds"] = sum(r.get("gpu_seconds") or 0.0 for _, _, r in parts)
    out["end_reason"] = "merged from %d runs: %s" % (len(parts), "; ".join(
        "%s (%s)" % (shown, r.get("end_reason")) for shown, _, r in parts))
    out["exit_code"] = max(r.get("exit_code") or 0 for _, _, r in parts)
    out["host"] = ", ".join(sorted({str(r.get("host")) for _, _, r in parts}))
    out["code_commit"] = ", ".join(sorted({str(r.get("code_commit")) for _, _, r in parts}))
    out["started_utc"] = ", ".join(str(r.get("started_utc")) for _, _, r in parts)
    out["test_guard_refused"] = [x for _, _, r in parts for x in r.get("test_guard_refused") or []]
    return out


def main_merge(paths, out_dir=None):
    """--merge FILE FILE [...]: writes <the first file's results directory>/../merged/ (results/merged/ for
    results/only101 + results/only202; refused if it holds a result)."""
    parts = []
    for p in paths:
        path = Path(p).resolve()
        raw = path.read_bytes()
        try:
            shown = str(path.relative_to(REPO))
        except ValueError:
            shown = str(path)
        parts.append((shown, hashlib.sha256(raw).hexdigest(), json.loads(raw.decode("utf-8"))))
    try:
        res = merge(parts)
    except MergeRefused as e:
        print("REFUSED: %s" % e)
        return 1
    first = Path(paths[0]).resolve().parent
    root = first.parent if first.name.startswith("only") else first
    out_dir = Path(out_dir) if out_dir else root / MERGED_DIR
    if (out_dir / RESULT_JSON).exists() or (out_dir / SUMMARY_MD).exists():
        print("REFUSED: %s already holds a merged result (existing records are never overwritten)" % out_dir)
        return 1
    rec16 = read_sb16_recorded(res)
    note = ("%s；" % res["smoke"] if res.get("smoke") else "") + "由 %d 次运行的结果合并：%s" % (
        len(parts), "、".join("`%s`" % s for s, _, _ in parts))
    an = write_outputs(res, rec16, out_dir, note, intervals(res))
    print("merged %d results into %s: %s" % (len(parts), out_dir, ", ".join(
        "%s %s (from %s)" % (u["name"], u.get("status"), u["merged_from"]) for u in res["units"])))
    print("verdict: %s%s" % (an["verdict"]["word"], "" if not an["verdict"]["listed"] else " (%s)" % "; ".join(
        an["verdict"]["listed"])))
    return 0


def main(argv=None):
    SD.install_test_guard()
    argv = sys.argv[1:] if argv is None else argv
    print(SD.SANDBOX_LABEL)
    if argv and argv[0] == "--merge":
        return main_merge(argv[1:])
    text = Path(argv[0]).read_text(encoding="utf-8")
    res = json.loads(text)
    stored = res.pop("analysis")
    rec16 = read_sb16_recorded(res)
    got = analyze(res, rec16)
    if "intervals" in stored:
        got["intervals"] = intervals(res)
    same = AN6._plain(got) == AN6._plain(stored)
    line1 = text.split("\n", 1)[0] == first_line(stored["verdict"]["word"])
    print("first line: %s" % text.split("\n", 1)[0])
    print("verdict recomputed: %s (stored: %s)" % (got["verdict"]["word"], stored["verdict"]["word"]))
    print("analysis recomputed from %s: %s" % (argv[0], "equal to the stored one" if same else "DIFFERENT"))
    ok = same and line1 and got["verdict"]["word"] in WORDS
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
