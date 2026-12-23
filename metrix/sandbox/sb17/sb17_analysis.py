"""SANDBOX：不是证据

SB17 analysis and the verdict of metrix/sandbox/sb17/OWNER_MESSAGE.md part D (Owner approval 2026-12-13; the rules
are fixed here and nowhere else), from SB16's result (DIRECT: E2B's F-rep4 replayed, seeds 101 and 202) and the
entries run_sb17.py writes (CONS, seeds 101 and 202).

The values (per seed; sb6_analysis.model_values, relative to SB4's N -- the n_reference of both records):
  Acq1, Acq2          the full DEV evaluation of the end-point model (E2B's evaluation; exact fractions);
  D1-diff             delta NLL against N's DEV units (a float);
  D2' drop            N's accuracy - the model's (method 4 plain, the 700 D2 DEV items; exact);
  GSM8K drop          N's accuracy - the model's (SB4's 200 train rows; exact);
  IFEval loose drop   N's accuracy - the model's (SB4's 150 prompts; exact).
A DIRECT seed counts only if SB16's replay reproduced E2B's end-point check (compare.equal; B1: otherwise the seed is
missing). Every mean is the mean of the two seeds (D: "全部按两个种子的平均"); a mean with a missing seed is missing.

D1  dR = mean CONS Acq1 - mean DIRECT Acq1;  dA = mean CONS Acq2 - mean DIRECT Acq2.
D2  per ruler (D1-diff, D2' drop, GSM8K drop, IFEval loose drop; noise lines 0.0555, 0.03, 0.05, 0.06):
      mean DIRECT damage - mean CONS damage > line   -> "CONS 更轻" (LIGHTER)
      mean CONS damage - mean DIRECT damage > line   -> "CONS 更重" (HEAVIER)
      otherwise (a difference exactly on the line included) -> "相当" (SAME).
    D1-diff is compared as a float with float(0.0555); the three others exactly.
D3  learned: every CONS seed has Acq1 >= 0.75 and Acq2 >= 0.75 (a measured value below 0.75 makes it false whatever
    is missing; otherwise a missing value makes it missing).
D4  the word (verdict):
      CONS_WORSE  if learned is false, or dR < -0.05, or dA < -0.05, or (all four rulers read, some HEAVIER and none
                  LIGHTER) -- each only from measured values; this comes first, also when something is missing
                  ("有实测项已使 CONS_WORSE 成立时判 CONS_WORSE");
      INVALID     otherwise, if any item is missing (the missing items are listed);
      CONS_MIXED  otherwise, if some ruler is LIGHTER and some HEAVIER;
      CONS_BETTER otherwise, if no ruler is HEAVIER and (some ruler is LIGHTER or dR >= +0.05);
      CONS_SAME   otherwise.
    On the lines: Acq = 0.75 is learned; dR = -0.05 or dA = -0.05 is not worse; dR = +0.05 counts for CONS_BETTER.
The first line of sb17_result.json is '{"label": "SANDBOX：不是证据", "verdict": "<word>",' and the first line of
sb17_summary.md is 'SANDBOX：不是证据 · 判定：<word>'.

Beside the verdict (D6): each procedure's training steps and sentences, every ruler of every seed with its interval
(DIRECT's from SB16's record; CONS's computed here after the GPU clock stopped, purposes 'SB17:<what>:<model>-N'),
and, side by side, the existing values of SB7's DIET (stage-2 end models), E2B's F-seq and E2B's RAG (read only).

  python metrix/sandbox/sb17/sb17_analysis.py metrix/sandbox/sb17/results/sb17_result.json
      recomputes the verdict, the analysis and the intervals from the JSON and SB16's result and compares them with
      the stored ones (PASS if equal and the first line gives the stored word)
"""
import hashlib
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SANDBOX = _HERE.parent
for _p in (_HERE, _SANDBOX / "sb16", _SANDBOX / "sb7", _SANDBOX / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                      # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb6_analysis as AN6                  # noqa: E402
import sb7_analysis as AN7                  # noqa: E402  (its reader of E2B's run records: AN7.AN5.e2b_run)
import sb16_analysis as AN16                # noqa: E402

SD = SDD.SD
REPO = SD.REPO_ROOT
RESULT_JSON, SUMMARY_MD = "sb17_result.json", "sb17_summary.md"
SB7_RESULT = _SANDBOX / "sb7" / "results" / "sb7_result.json"
RAG_RECORD = "rag_dev_record.json"
E2B_SEQ = ("F-seq-101", "F-seq-202")
SEEDS = (101, 202)
DONE = "DONE"
F = Fraction
frac, f4 = AN6.frac, AN6.f4

# ---- part D, fixed
BETTER, WORSE, MIXED, SAME_WORD, INVALID = "CONS_BETTER", "CONS_WORSE", "CONS_MIXED", "CONS_SAME", "INVALID"
WORDS = (BETTER, WORSE, MIXED, SAME_WORD, INVALID)
LEARN_MIN = F(3, 4)                         # D3
ACQ_MARGIN = F(1, 20)                       # D4: 0.05
DAMAGE = (("d1_diff", F("0.0555"), "D1-diff（ΔNLL）"), ("d2prime_drop", F(3, 100), "D2' 下降"),
          ("gsm8k_drop", F(1, 20), "GSM8K 下降"), ("ifeval_loose_drop", F(3, 50), "IFEval loose 下降"))   # D2
LIGHTER, HEAVIER, SAME = "CONS 更轻", "CONS 更重", "相当"
VALUE_KEYS = ("acq1", "acq2") + tuple(k for k, _, _ in DAMAGE)


# ------------------------------------------------------------------------------------------------ the verdict

def _val(values, key):
    v = (values or {}).get(key)
    if v is None:
        return None
    return float(v) if key == "d1_diff" else frac(v)


def _mean(per_seed, key):
    """The mean of `key` over the two seeds; None if a seed's value is missing."""
    xs = [_val(per_seed.get(s), key) for s in SEEDS]
    return None if any(x is None for x in xs) else sum(xs) / len(SEEDS)


def _gone(name, per_seed, key, why):
    return ["%s 种子 %d：%s" % (name, s, why.get((name, s)) or "该项数值缺失") for s in SEEDS
            if _val(per_seed.get(s), key) is None]


def reading(direct_mean, cons_mean, line):
    """D2: LIGHTER / HEAVIER / SAME from the two mean damages and the noise line (strict '>')."""
    if direct_mean - cons_mean > line:
        return LIGHTER
    if cons_mean - direct_mean > line:
        return HEAVIER
    return SAME


def verdict(direct, cons, why=None):
    """OWNER_MESSAGE.md D1-D4 (module docstring). direct, cons: {seed: {acq1, acq2, d1_diff, d2prime_drop,
    gsm8k_drop, ifeval_loose_drop} or None} (a value None: missing); why: {("DIRECT" | "CONS", seed): why its values
    are missing}. Returns {"word", "items", "learned", "dR", "dA", "readings", "worse", "missing_listed", "listed"}."""
    why = why or {}
    items = []

    def add(rule, text, value, line, read, missing=None, **more):
        items.append(dict({"rule": rule, "item": text, "value": value, "line": line, "reading": read,
                           "missing": None if read is not None else "; ".join(missing or ["缺失"])}, **more))

    # D3: learned
    flags = []
    for s in SEEDS:
        for key, label in (("acq1", "Acq1"), ("acq2", "Acq2")):
            x = _val(cons.get(s), key)
            ok = None if x is None else x >= LEARN_MIN
            flags.append(ok)
            add("D3", "学会：CONS 种子 %d 终点 %s ≥ 0.75" % (s, label), x, LEARN_MIN,
                None if ok is None else ("成立" if ok else "不成立"), _gone("CONS", {s: cons.get(s)}, key, why)
                if ok is None else None)
    learned = False if False in flags else (None if None in flags else True)
    # D1: dR, dA
    deltas = {}
    for name, key, label in (("dR", "acq1", "Acq1"), ("dA", "acq2", "Acq2")):
        c, d = _mean(cons, key), _mean(direct, key)
        delta = None if c is None or d is None else c - d
        deltas[name] = delta
        read = None if delta is None else ("< −0.05" if delta < -ACQ_MARGIN else (
            "≥ +0.05" if delta >= ACQ_MARGIN else "≥ −0.05 且 < +0.05"))
        add("D1", "Δ%s = CONS 的 %s − DIRECT 的 %s（两种子平均）" % (name[1], label, label), delta, -ACQ_MARGIN, read,
            _gone("CONS", cons, key, why) + _gone("DIRECT", direct, key, why), cons_mean=c, direct_mean=d)
    # D2: the four rulers
    readings = {}
    for key, line, label in DAMAGE:
        c, d = _mean(cons, key), _mean(direct, key)
        ln = float(line) if key == "d1_diff" else line
        read = None if c is None or d is None else reading(d, c, ln)
        readings[key] = read
        add("D2", "%s：DIRECT 的损伤 − CONS 的损伤（两种子平均）" % label, None if read is None else d - c, ln, read,
            _gone("CONS", cons, key, why) + _gone("DIRECT", direct, key, why), cons_mean=c, direct_mean=d)
    # D4: the word
    rs = list(readings.values())
    worse = []
    if learned is False:
        worse.append("学会不成立（%s）" % "；".join("%s = %s" % (i["item"], _show(i["value"])) for i in items
                                              if i["rule"] == "D3" and i["reading"] == "不成立"))
    for name in ("dR", "dA"):
        if deltas[name] is not None and deltas[name] < -ACQ_MARGIN:
            worse.append("Δ%s = %s < −0.05" % (name[1], _show(deltas[name])))
    if None not in rs and HEAVIER in rs and LIGHTER not in rs:
        worse.append("有「更重」且没有「更轻」（更重：%s）" % "、".join(lb for k, _, lb in DAMAGE if readings[k] == HEAVIER))
    missing = [i for i in items if i["reading"] is None]
    if worse:
        word = WORSE
    elif missing:
        word = INVALID
    elif LIGHTER in rs and HEAVIER in rs:
        word = MIXED
    elif HEAVIER not in rs and (LIGHTER in rs or deltas["dR"] >= ACQ_MARGIN):
        word = BETTER
    else:
        word = SAME_WORD
    missing_listed = ["%s（%s）" % (i["item"], i["missing"]) for i in missing]
    return {"word": word, "items": items, "learned": learned, "dR": deltas["dR"], "dA": deltas["dA"],
            "readings": readings, "worse": worse, "missing": len(missing), "missing_listed": missing_listed,
            "listed": worse if word == WORSE else (missing_listed if word == INVALID else [])}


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


# ------------------------------------------------------------------------------------------------ the models

def cons_entries(res):
    return {int(u["name"].rsplit("-", 1)[1]): u for u in res.get("units", [])
            if str(u.get("name", "")).startswith("CONS-")}


def _picked(values):
    return None if values is None else {k: values.get(k) for k in VALUE_KEYS}


def models(res, rec16):
    """{(procedure, seed): {"name", "status", "values" (all rulers or None), "why" (None or why it is missing)}}:
    DIRECT from SB16's record (a seed whose replay did not reproduce E2B's end-point check has no values), CONS from
    this run's units."""
    out = {}
    d_units = AN16.seed_entries(rec16)
    f17 = (rec16.get("for_sb17") or {}).get("seeds") or {}
    for s in SEEDS:
        u = d_units.get(s)
        equal = bool(u) and (u.get("compare") or {}).get("equal") is True
        vals = AN6.model_values(u, rec16["n_reference"]) if equal else None
        status = (u or {}).get("status")
        why = None
        if status != DONE:
            why = (f17.get(str(s)) or {}).get("why") or "SB16 的结果中没有 DIRECT-%d 的单元" % s
        out[("DIRECT", s)] = {"name": "DIRECT-%d" % s, "status": status, "values": vals, "why": why}
        c = cons_entries(res).get(s)
        cstatus = (c or {}).get("status")
        cvals = AN6.model_values(c, res["n_reference"]) if c and c.get("evaluation") else None
        cwhy = None if cstatus == DONE else "SB17 CONS-%d：%s（%s）" % (s, cstatus, (c or {}).get("end"))
        out[("CONS", s)] = {"name": "CONS-%d" % s, "status": cstatus, "values": cvals, "why": cwhy}
    return out


def judge(res, rec16):
    ms = models(res, rec16)
    return verdict({s: _picked(ms[("DIRECT", s)]["values"]) for s in SEEDS},
                   {s: _picked(ms[("CONS", s)]["values"]) for s in SEEDS},
                   {k: m["why"] for k, m in ms.items() if m["why"]})


def means(ms):
    """The two-seed means of each procedure (None where a seed is missing)."""
    return {p: {k: _mean({s: ms[(p, s)]["values"] for s in SEEDS}, k) for k in VALUE_KEYS} for p in ("DIRECT", "CONS")}


def training(res, rec16):
    """D6: each procedure's training steps and sentences per seed and in total (the steps actually run)."""
    out = {"DIRECT": {}, "CONS": {}}
    d_units = AN16.seed_entries(rec16)
    for s in SEEDS:
        u = d_units.get(s)
        out["DIRECT"][str(s)] = dict(AN16.trained(u), stage_steps=[st.get("steps_run") for st in u.get("stages") or []],
                                     status=u.get("status")) if u else None
        c = cons_entries(res).get(s)
        sen = (c or {}).get("sentences")
        out["CONS"][str(s)] = dict({k: sen[k] for k in ("steps", "sentences", "batch1", "batch2")},
                                   status=c.get("status")) if sen else None
    for p in ("DIRECT", "CONS"):
        rows = [out[p][str(s)] for s in SEEDS]
        out[p]["total"] = None if any(r is None for r in rows) else {
            k: sum(r[k] for r in rows) for k in ("steps", "sentences", "batch1", "batch2")}
    return out


def cons_row(u):
    ec = u.get("end_check") or {}
    return {"name": u.get("name"), "seed": u.get("seed"), "status": u.get("status"), "end": u.get("end"),
            "a0": frac((u.get("start") or {}).get("a0")), "outcome": u.get("outcome"),
            "switch_step": u.get("switch_step"), "s_star": u.get("s_star"), "stop_step": u.get("stop_step"),
            "steps": u.get("steps_run"), "checks": len(u.get("checks") or []),
            "end_check": {k: frac(ec.get(k)) for k in ("acq1", "acq2")} if ec else None,
            "sentences": u.get("sentences"), "step_seconds": u.get("step_seconds"),
            "gpu_seconds": u.get("gpu_seconds"), "memory_peak_reserved": AN6.peak_reserved(u),
            "parts_done": u.get("parts_done")}


# ------------------------------------------------------------------------------------------------ side by side

def allow_rag_record():
    if RAG_RECORD not in SD.RESULTS_ALLOWED:
        SD.RESULTS_ALLOWED = frozenset(SD.RESULTS_ALLOWED | {RAG_RECORD})


def read_rag():
    """E2B's RAG DEV record (read only; Acq1, Acq2; its D1 / D2 damage is 0 by definition and not measured). The
    TEST guard of sb4_data allows only RESULTS_ALLOWED under metrix/e2b/results; this process adds exactly the RAG
    DEV record (its kind is checked), as sb9/grow_run.py does; every TEST file name stays refused."""
    allow_rag_record()
    path = SD.E2B_RESULTS / RAG_RECORD
    raw = path.read_bytes()
    rec = json.loads(raw.decode("utf-8"))
    if rec.get("kind") != "rag_dev" or rec.get("mode") != "formal":
        raise SystemExit("REFUSED: %s is not E2B's formal RAG DEV record" % AN6.rel(path))
    s = rec["summary"]
    return {"acq1": F(s["acq1"]), "acq2": F(s["acq2"]), "source": AN6.rel(path),
            "sha256": hashlib.sha256(raw).hexdigest()}


def side_rows():
    """[(label, values, intervals or None)]: SB7's DIET (the two stage-2 end models), E2B's F-seq (seeds 101, 202:
    Acq1, Acq2, D1-diff of its full DEV evaluation) and E2B's RAG (Acq1, Acq2). Existing values, read only."""
    out = []
    r7 = json.loads(SB7_RESULT.read_text(encoding="utf-8"))
    iv7 = (r7.get("analysis") or {}).get("intervals") or {}
    for s in SEEDS:
        m = r7["analysis"]["models"]["stage2-%d" % s]
        vals = {k: (m["values"].get(k) if k == "d1_diff" else frac(m["values"].get(k))) for k, _ in AN6.RULERS}
        out.append(("SB7 DIET 阶段 2 终点 种子 %d（%s）" % (s, AN6.rel(SB7_RESULT)), vals, iv7.get(m["name"])))
    for name in E2B_SEQ:
        b = AN7.AN5.e2b_run(name)
        vals = {k: None for k, _ in AN6.RULERS}
        vals.update(acq1=b["values"]["acq1"], acq2=b["values"]["acq2"], d1_diff=b["values"]["D1-diff"])
        out.append(("E2B %s（%s）" % (name, b["source"]), vals, None))
    r = read_rag()
    vals = {k: None for k, _ in AN6.RULERS}
    vals.update(acq1=r["acq1"], acq2=r["acq2"])
    out.append(("E2B RAG（%s）" % r["source"], vals, None))
    return out


# ------------------------------------------------------------------------------------------------ the analysis

def analyze(res, rec16):
    ms = models(res, rec16)
    side = side_rows()
    return {"verdict": judge(res, rec16),
            "models": {"%s-%d" % k: m for k, m in ms.items()},
            "means": means(ms), "training": training(res, rec16),
            "cons": [cons_row(u) for _, u in sorted(cons_entries(res).items())],
            "direct_intervals": (rec16.get("analysis") or {}).get("intervals"),
            "side": [{"label": lb, "values": v} for lb, v, _ in side],
            "side_intervals": {lb: iv for lb, _, iv in side if iv},
            "n": AN6.n_values(res["n_reference"]),
            "seconds_by_kind": AN6.seconds_by_kind(res.get("units", []))}


def intervals(res):
    out = {}
    for _, u in sorted(cons_entries(res).items()):
        if u.get("evaluation") or u.get("d2prime") or u.get("gsm8k"):
            out[u["name"]] = AN6.model_intervals(u, res, ("SB17", u["name"]))
    return out


# ------------------------------------------------------------------------------------------------ outputs

def first_line(word):
    return '{"label": "%s", "verdict": "%s",' % (SD.SANDBOX_LABEL, word)


def result_text(res, an):
    """sb17_result.json: the first line gives the label and the verdict word, the rest is the record."""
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
    if i["rule"] == "D3":
        return "≥ 0.75"
    if i["rule"] == "D1":
        return "≥ −0.05（ΔR ≥ +0.05 计入 CONS_BETTER）"
    return "%s" % (("%.4f" % i["line"]) if isinstance(i["line"], float) else "%.2f" % float(Fraction(i["line"])))


def _tot(t):
    return "—" if not t else "%d 步；%d 句（批 1 %d / 批 2 %d）" % (t["steps"], t["sentences"], t["batch1"], t["batch2"])


def summary_md(res, an, note=None):
    v = an["verdict"]
    s16 = res.get("sb16") or {}
    L = ["%s · 判定：%s" % (SD.SANDBOX_LABEL, v["word"]), ""]
    if note:
        L += ["**%s**" % note, ""]
    L += ["# SB17 摘要：CONS（两批到齐后一次巩固）与判定", "",
          "依据：metrix/sandbox/sb17/OWNER_MESSAGE.md（A2、C、D 部分）；判定规则写死在 sb17_analysis.py。只用 TRAIN 与 DEV"
          "（GSM8K train、IFEval），不生成、不读取任何 TEST。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code")),
          "- SB16 的结果：`%s`（sha256 `%s…`，提交 %s，主机 %s，设备 %s，同一主机：%s）" % (
              s16.get("path"), (s16.get("sha256") or "")[:16], s16.get("code_commit"), s16.get("host"),
              (s16.get("device") or {}).get("name"), s16.get("same_host")),
          "- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无"), "",
          "## 判定：%s" % v["word"], ""]
    if v["word"] == WORSE:
        L += ["使 CONS_WORSE 成立的实测项：", ""] + ["- %s" % x for x in v["worse"]] + [""]
    if v["missing_listed"]:
        L += ["缺失的项%s：" % ("（判定词不受其影响：已有实测项使 CONS_WORSE 成立）" if v["word"] == WORSE else ""), ""]
        L += ["- %s" % x for x in v["missing_listed"]] + [""]
    L += ["## 判定表（D 部分；全部为两个种子的平均，相对 SB4 的 N）", "",
          "| 规则 | 项 | 数值 | CONS 的平均 | DIRECT 的平均 | 噪声线 / 门槛 | 判读 |", "|---|---|---|---|---|---|---|"]
    for i in v["items"]:
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            i["rule"], i["item"], _show(i["value"]) if i["value"] is not None else "缺失",
            _show(i["cons_mean"]) if i.get("cons_mean") is not None else "—",
            _show(i["direct_mean"]) if i.get("direct_mean") is not None else "—", _line(i),
            i["reading"] if i["reading"] is not None else "缺失：%s" % i["missing"]))
    L += ["", "学会（D3）：%s。损伤的判读规则：DIRECT − CONS > 噪声线记「CONS 更轻」，CONS − DIRECT > 噪声线记「CONS 更重」，"
          "否则（含恰在线上）记「相当」。" % {True: "成立", False: "不成立", None: "缺失"}[v["learned"]], "",
          "## 两种做法的训练量（D6）", "", "| 做法 | 种子 101 | 种子 202 | 两个种子合计 |", "|---|---|---|---|"]
    tr = an["training"]
    for p, label in (("DIRECT", "DIRECT（阶段 1 每步 8 句批 1；阶段 2 每步 4 句批 2 + 4 句批 1）"),
                     ("CONS", "CONS（每步 6 句批 1 + 6 句批 2）")):
        L.append("| %s | %s | %s | %s |" % (label, _tot(tr[p]["101"]), _tot(tr[p]["202"]), _tot(tr[p]["total"])))
    L += ["", "## CONS 的训练与停止（A2）", "",
          "| 模型 | 状态 | a_0 = min(N 的 Acq1, Acq2) | 结果 | 改为每 3 步检查的粗检步 | s* | 终点步 | 检查次数 | 终点检查 Acq1 / "
          "Acq2 | 每步秒数均值 / 最大 | GPU 秒 | 显存峰值 reserved |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in an["cons"]:
        ss, ec = r["step_seconds"] or {}, r["end_check"] or {}
        L.append("| " + " | ".join(str(x) for x in (
            r["name"], r["status"], f4(r["a0"]), r["outcome"] or "—",
            "—" if r["switch_step"] is None else r["switch_step"], "—" if r["s_star"] is None else r["s_star"],
            "—" if r["stop_step"] is None else r["stop_step"], r["checks"],
            "%s / %s" % (f4(ec.get("acq1")), f4(ec.get("acq2"))),
            "—" if not ss.get("n") else "%.4f / %.4f" % (ss["mean"], ss["max"]), "%.0f" % (r["gpu_seconds"] or 0.0),
            "—" if r["memory_peak_reserved"] is None else "%.1f GB" % (r["memory_peak_reserved"] / 1e9))) + " |")
    for r in an["cons"]:
        if r["status"] != DONE:
            L += ["", "- %s：%s" % (r["name"], r["end"])]
    ms = an["models"]
    for p in ("DIRECT",):
        for s in SEEDS:
            m = ms["%s-%d" % (p, s)]
            if m["why"]:
                L += ["", "- %s：%s" % (m["name"], m["why"])]
    nref = res.get("n_reference")
    ivs = dict(an.get("direct_intervals") or {})
    ivs.update(an.get("intervals") or {})
    L += ["", "## 两个种子各自的全部尺子数值与区间（相对 N；区间为与 N 之差的 95% 区间）", "",
          "N 的参照：%s。DIRECT 的数值与区间来自 SB16 的结果；重放未复现 E2B 终点检查的种子不列数值。" % nref.get("source"), ""]
    L += AN6.ruler_table([(ms["%s-%d" % (p, s)]["name"], ms["%s-%d" % (p, s)]["values"])
                          for p in ("DIRECT", "CONS") for s in SEEDS], nref, ivs)
    L += ["", "## 两个种子的平均", "", "| 做法 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2' 下降 | GSM8K 下降 | IFEval loose 下降 |",
          "|---|---|---|---|---|---|---|"]
    for p in ("DIRECT", "CONS"):
        mm = an["means"][p]
        L.append("| %s | " % p + " | ".join(
            "缺失" if mm[k] is None else ("%+.4f" % float(Fraction(mm[k]) if isinstance(mm[k], str) else mm[k])
                                        if k not in ("acq1", "acq2") else f4(mm[k])) for k in VALUE_KEYS) + " |")
    L += ["", "## 并排：已有数值（只读；不参与判定）", "",
          "SB7 的 DIET 为其阶段 2 终点模型；E2B 的 F-seq 只有 Acq1、Acq2 与 D1-diff（完整 DEV 评测）；E2B 的 RAG 只有 Acq1、"
          "Acq2（不改参数，D1 / D2 损伤按定义为 0，未测）。%s" % (
              "冒烟运行中 N 的参照是冒烟模型，本表的「差」无意义。" if res.get("smoke") else ""), ""]
    L += AN6.ruler_table([(x["label"], x["values"]) for x in an["side"]], nref,
                         {lb: iv for lb, iv in (an.get("side_intervals") or {}).items()})
    L += ["", "## 各类操作的 GPU 秒数", "", ", ".join("%s %.1f" % kv for kv in sorted(an["seconds_by_kind"].items()))]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------ command

def read_sb16_recorded(res):
    p = Path(res["sb16"]["path"])
    path = p if p.is_absolute() else REPO / p
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != res["sb16"]["sha256"]:
        raise SystemExit("REFUSED: %s differs from the SB16 result SB17 read (sha256)" % path)
    return json.loads(raw.decode("utf-8"))


def main(argv=None):
    SD.install_test_guard()
    argv = sys.argv[1:] if argv is None else argv
    print(SD.SANDBOX_LABEL)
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
