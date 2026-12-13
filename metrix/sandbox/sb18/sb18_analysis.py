"""SANDBOX：不是证据

SB18 analysis and the verdict of metrix/sandbox/sb18/OWNER_MESSAGE.md part D (Owner approval 2026-12-13; the rules
are fixed here and nowhere else), from SB16's result (DIRECT), SB17's result (CONS) and the entries run_sb18.py writes
(PARA, seeds 101 and 202). The verdict is computed twice with the same function: against CONS (the verdict word) and
against DIRECT (the second line; its words start with VS_DIRECT_ and do not change the first).

The values (per seed; sb6_analysis.model_values, relative to SB4's N -- the n_reference of the three records, checked
equal by run_sb18.py): Acq1, Acq2 (the full DEV evaluation of the end-point model; exact), D1-diff (float), D2' drop,
GSM8K drop, IFEval loose drop (exact). A DIRECT seed counts only if SB16's replay reproduced E2B's end-point check; a
record that is absent or fails a check of run_sb18.read_record has no values at all (C3). Every mean is the mean of
the two seeds; a mean with a missing seed is missing.

D1  dR = mean PARA Acq1 - mean control Acq1;  dA = mean PARA Acq2 - mean control Acq2.
    Per ruler (D1-diff, D2' drop, GSM8K drop, IFEval loose drop; noise lines 0.0555, 0.03, 0.05, 0.06; SB17's way):
      mean control damage - mean PARA damage > line  -> "PARA 更轻" (LIGHTER)
      mean PARA damage - mean control damage > line  -> "PARA 更重" (HEAVIER)
      otherwise (a difference exactly on the line included) -> "相当" (SAME).
    The step ratio = mean PARA stop step / mean control stop step. PARA's and CONS's stop step is the end-point step
    (NEVER: 300, the cap). DIRECT's is the sum of its two stages' steps (see NOTES).
D2  learned: every PARA seed has Acq1 >= 0.75 and Acq2 >= 0.75 (a measured value below 0.75 makes it false whatever
    is missing; otherwise a missing value makes it missing).
D3  the word:
      PARA_WORSE   if learned is false, or dR < -0.05, or dA < -0.05, or (all four rulers read, some HEAVIER and none
                   LIGHTER) -- each only from measured values; this comes first, also when something is missing;
      INVALID      otherwise, if any item is missing (the missing items are listed);
      PARA_MIXED   otherwise, if some ruler is LIGHTER and some HEAVIER;
      PARA_BETTER  otherwise, if some ruler is LIGHTER, or (dR + dA) / 2 >= +0.05, or the step ratio <= 0.75
                   (at this point learned holds, dR >= -0.05, dA >= -0.05 and no ruler is HEAVIER);
      PARA_SAME    otherwise.
    On the lines: Acq = 0.75 is learned; dR = -0.05 or dA = -0.05 is not worse; (dR + dA) / 2 = +0.05 and a step
    ratio = 0.75 count for PARA_BETTER; a damage difference equal to its noise line is SAME.
D4  the same against DIRECT: VS_DIRECT_PARA_BETTER / _WORSE / _MIXED / _SAME, VS_DIRECT_INVALID.
The first two lines of sb18_result.json are '{"label": "SANDBOX：不是证据", "verdict": "<word>",' and
' "verdict_vs_direct": "<VS_DIRECT word>",'; the first two lines of sb18_summary.md are
'SANDBOX：不是证据 · 判定：<word>' and '对照 DIRECT 的判定：<VS_DIRECT word>'.

Beside the verdicts (D6): the three procedures' rulers of both seeds with their intervals side by side (DIRECT's and
CONS's intervals from their records; PARA's computed here after the GPU clock stopped, purposes
'SB18:<what>:<model>-N'), the two-seed means, the training steps and sentences, and the accuracy per DEV template
(the learned facts of both batches in the full DEV evaluation's per-question rows), the three templates whose entity
spelling differs from the training sentence (FOCUS) marked.

  python metrix/sandbox/sb18/sb18_analysis.py metrix/sandbox/sb18/results/sb18_result.json
      recomputes both verdicts, the analysis and the intervals from the JSON and the SB16 / SB17 results it names
      and compares them with the stored ones (PASS if equal and the first two lines give the stored words)
"""
import hashlib
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SANDBOX = _HERE.parent
for _p in (_HERE, _SANDBOX / "sb17", _SANDBOX / "sb16", _SANDBOX / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb17_analysis as AN17                # noqa: E402  (puts sb16, sb7, sb6, sb4, sb3 and metrix/e2b/src on sys.path)

AN6, AN16, SD = AN17.AN6, AN17.AN16, AN17.SD
REPO = SD.REPO_ROOT
RESULT_JSON, SUMMARY_MD = "sb18_result.json", "sb18_summary.md"
SEEDS = AN17.SEEDS
DONE = "DONE"
F = Fraction
frac, f4 = AN6.frac, AN6.f4

# ---- part D, fixed
WORDS = ("PARA_BETTER", "PARA_WORSE", "PARA_MIXED", "PARA_SAME", "INVALID")
BETTER, WORSE, MIXED, SAME_WORD, INVALID = WORDS
VS_DIRECT = "VS_DIRECT_"
LEARN_MIN = F(3, 4)                          # D2
ACQ_MARGIN = F(1, 20)                        # 0.05: dR, dA not below -0.05; (dR + dA) / 2 >= +0.05
RATIO_MAX = F(3, 4)                          # the step ratio <= 0.75
S_MAX = 300                                  # "未到达按 300 计"
DAMAGE = AN17.DAMAGE                         # the rulers and the noise lines of SB17: 0.0555, 0.03, 0.05, 0.06
LIGHTER, HEAVIER, SAME = "PARA 更轻", "PARA 更重", "相当"
VALUE_KEYS = AN17.VALUE_KEYS
PROCEDURES = ("DIRECT", "CONS", "PARA")
FOCUS = ("capital.DEV.2", "founder.DEV.1", "river.DEV.2")
NOTES = (
    "步数比（以 CONS 为对照）：PARA 与 CONS 的停止步都是终点所在的步（未到达为 300）。",
    "步数比（以 DIRECT 为对照）：DIRECT 的步数取它两个阶段的步数之和（E2B 的停止步，种子 101 为 65 + 66，种子 202 为 "
    "67 + 63）。DIRECT 每步 8 句，PARA 每步 12 句，步数不是同一个单位：按句数算的比值另列在表中，不参与判定。",
)


def word_of(base, prefix=""):
    return prefix + base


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


def reading(control_mean, para_mean, line):
    """LIGHTER / HEAVIER / SAME from the two mean damages and the noise line (strict '>')."""
    if control_mean - para_mean > line:
        return LIGHTER
    if para_mean - control_mean > line:
        return HEAVIER
    return SAME


def step_ratio(steps_control, steps_para):
    """Mean PARA stop step / mean control stop step (exact); None if a seed's step is missing."""
    c = [(steps_control or {}).get(s) for s in SEEDS]
    p = [(steps_para or {}).get(s) for s in SEEDS]
    if any(x is None for x in c + p) or sum(c) == 0:
        return None
    return F(sum(p), sum(c))


def verdict(control, para, steps_control, steps_para, why=None, control_name="CONS", prefix=""):
    """OWNER_MESSAGE.md D (module docstring). control, para: {seed: {acq1, acq2, d1_diff, d2prime_drop, gsm8k_drop,
    ifeval_loose_drop} or None}; steps_*: {seed: stop step or None}; why: {(procedure, seed): why its values are
    missing}. Returns {"word", "control", "items", "learned", "dR", "dA", "mean_delta", "step_ratio", "readings",
    "worse", "better", "missing", "missing_listed", "listed"}."""
    why = why or {}
    items = []

    def add(rule, text, value, line, read, missing=None, **more):
        items.append(dict({"rule": rule, "item": text, "value": value, "line": line, "reading": read,
                           "missing": None if read is not None else "; ".join(missing or ["缺失"])}, **more))

    # D2: learned
    flags = []
    for s in SEEDS:
        for key, label in (("acq1", "Acq1"), ("acq2", "Acq2")):
            x = _val(para.get(s), key)
            ok = None if x is None else x >= LEARN_MIN
            flags.append(ok)
            add("学会", "PARA 种子 %d 终点 %s ≥ 0.75" % (s, label), x, LEARN_MIN,
                None if ok is None else ("成立" if ok else "不成立"),
                _gone("PARA", {s: para.get(s)}, key, why) if ok is None else None)
    learned = False if False in flags else (None if None in flags else True)
    # D1: dR, dA
    deltas = {}
    for name, key, label in (("dR", "acq1", "Acq1"), ("dA", "acq2", "Acq2")):
        p, c = _mean(para, key), _mean(control, key)
        delta = None if p is None or c is None else p - c
        deltas[name] = delta
        add("Δ", "Δ%s = PARA 的 %s − %s 的 %s（两种子平均）" % (name[1], label, control_name, label), delta,
            -ACQ_MARGIN, None if delta is None else ("< −0.05" if delta < -ACQ_MARGIN else "≥ −0.05"),
            _gone("PARA", para, key, why) + _gone(control_name, control, key, why), para_mean=p, control_mean=c)
    both = None if None in deltas.values() else (deltas["dR"] + deltas["dA"]) / 2
    add("Δ", "(ΔR + ΔA) / 2", both, ACQ_MARGIN, None if both is None else ("≥ +0.05" if both >= ACQ_MARGIN else
                                                                           "< +0.05"),
        ["ΔR 或 ΔA 缺失"])
    # D1: the four rulers
    readings = {}
    for key, line, label in DAMAGE:
        p, c = _mean(para, key), _mean(control, key)
        ln = float(line) if key == "d1_diff" else line
        read = None if p is None or c is None else reading(c, p, ln)
        readings[key] = read
        add("尺子", "%s：%s 的损伤 − PARA 的损伤（两种子平均）" % (label, control_name),
            None if read is None else c - p, ln, read,
            _gone("PARA", para, key, why) + _gone(control_name, control, key, why), para_mean=p, control_mean=c)
    # D1: the step ratio
    ratio = step_ratio(steps_control, steps_para)
    gone = ["%s 种子 %d：没有停止步（%s）" % (n, s, why.get((n, s)) or "训练没有做完")
            for n, st in (("PARA", steps_para), (control_name, steps_control)) for s in SEEDS
            if (st or {}).get(s) is None]
    add("步数比", "步数比 = PARA 的平均停止步 ÷ %s 的平均停止步" % control_name, ratio, RATIO_MAX,
        None if ratio is None else ("≤ 0.75" if ratio <= RATIO_MAX else "> 0.75"), gone,
        para_steps=[(steps_para or {}).get(s) for s in SEEDS],
        control_steps=[(steps_control or {}).get(s) for s in SEEDS])
    # D3: the word
    rs = list(readings.values())
    worse = []
    if learned is False:
        worse.append("学会不成立（%s）" % "；".join("%s = %s" % (i["item"], _show(i["value"])) for i in items
                                              if i["rule"] == "学会" and i["reading"] == "不成立"))
    for name in ("dR", "dA"):
        if deltas[name] is not None and deltas[name] < -ACQ_MARGIN:
            worse.append("Δ%s = %s < −0.05" % (name[1], _show(deltas[name])))
    if None not in rs and HEAVIER in rs and LIGHTER not in rs:
        worse.append("有「更重」且没有「更轻」（更重：%s）" % "、".join(lb for k, _, lb in DAMAGE if readings[k] == HEAVIER))
    missing = [i for i in items if i["reading"] is None]
    better = []
    if worse:
        word = WORSE
    elif missing:
        word = INVALID
    elif LIGHTER in rs and HEAVIER in rs:
        word = MIXED
    else:
        if LIGHTER in rs:
            better.append("某把尺子「更轻」（%s）" % "、".join(lb for k, _, lb in DAMAGE if readings[k] == LIGHTER))
        if both >= ACQ_MARGIN:
            better.append("(ΔR + ΔA) / 2 = %s ≥ +0.05" % _show(both))
        if ratio <= RATIO_MAX:
            better.append("步数比 = %s ≤ 0.75" % _show(ratio))
        word = BETTER if better else SAME_WORD
    missing_listed = ["%s（%s）" % (i["item"], i["missing"]) for i in missing]
    return {"word": word_of(word, prefix), "base_word": word, "control": control_name, "items": items,
            "learned": learned, "dR": deltas["dR"], "dA": deltas["dA"], "mean_delta": both, "step_ratio": ratio,
            "readings": readings, "worse": worse, "better": better, "missing": len(missing),
            "missing_listed": missing_listed,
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

_STUB16 = {"units": [], "for_sb17": {}, "n_reference": None}


def para_entries(res):
    return {int(u["name"].rsplit("-", 1)[1]): u for u in res.get("units", [])
            if str(u.get("name", "")).startswith("PARA-")}


def _unusable(res, key):
    """None if the record `key` ('sb16' / 'sb17') was read and passed its checks, else why it is not used."""
    r = res.get(key) or {}
    return None if r.get("usable") else "%s 的结果不可用：%s" % (key.upper(), r.get("why") or "没有读取")


def models(res, rec16, rec17):
    """{(procedure, seed): {"name", "status", "values" (all rulers or None), "why", "steps" (the stop step or None),
    "sentences", "unit" (the record's unit or None)}}: DIRECT from SB16's record, CONS from SB17's, PARA from this
    run's units. A record that is None (absent or refused by a check) gives no values."""
    out = {}
    m16 = AN17.models({"units": []}, rec16) if rec16 is not None else {}
    m17 = AN17.models(rec17, _STUB16) if rec17 is not None else {}
    d_units = AN16.seed_entries(rec16) if rec16 is not None else {}
    c_units = AN17.cons_entries(rec17) if rec17 is not None else {}
    for s in SEEDS:
        if rec16 is None:
            out[("DIRECT", s)] = {"name": "DIRECT-%d" % s, "status": None, "values": None, "steps": None,
                                  "sentences": None, "why": _unusable(res, "sb16"), "unit": None}
        else:
            m, u = m16[("DIRECT", s)], d_units.get(s)
            tr = AN16.trained(u) if u and m["values"] is not None else None
            out[("DIRECT", s)] = dict(m, steps=tr["steps"] if tr else None, sentences=tr, unit=u,
                                      why=m["why"] or (None if m["values"] is not None else
                                                       "SB16 %s：重放与 E2B 的终点检查不同" % m["name"]))
        if rec17 is None:
            out[("CONS", s)] = {"name": "CONS-%d" % s, "status": None, "values": None, "steps": None,
                                "sentences": None, "why": _unusable(res, "sb17"), "unit": None}
        else:
            m, u = m17[("CONS", s)], c_units.get(s)
            out[("CONS", s)] = dict(m, steps=_stop_step(u), sentences=(u or {}).get("sentences"), unit=u)
        p = para_entries(res).get(s)
        status = (p or {}).get("status")
        vals = AN6.model_values(p, res["n_reference"]) if p and p.get("evaluation") else None
        out[("PARA", s)] = {"name": "PARA-%d" % s, "status": status, "values": vals, "steps": _stop_step(p),
                            "sentences": (p or {}).get("sentences"), "unit": p,
                            "why": None if status == DONE else "SB18 PARA-%d：%s（%s）" % (s, status,
                                                                                       (p or {}).get("end"))}
    return out


def _stop_step(u):
    """The end-point step of a CONS / PARA unit whose training finished (NEVER: the cap)."""
    if not u or "train" not in (u.get("parts_done") or []) or u.get("stop_step") is None:
        return None
    return u["stop_step"]


def _picked(values):
    return None if values is None else {k: values.get(k) for k in VALUE_KEYS}


def judge(ms, control):
    """The verdict against `control` ('CONS': the word; 'DIRECT': the VS_DIRECT_ word)."""
    return verdict({s: _picked(ms[(control, s)]["values"]) for s in SEEDS},
                   {s: _picked(ms[("PARA", s)]["values"]) for s in SEEDS},
                   {s: ms[(control, s)]["steps"] for s in SEEDS}, {s: ms[("PARA", s)]["steps"] for s in SEEDS},
                   {k: m["why"] for k, m in ms.items() if m["why"]}, control,
                   "" if control == "CONS" else VS_DIRECT)


def means(ms):
    return {p: {k: _mean({s: ms[(p, s)]["values"] for s in SEEDS}, k) for k in VALUE_KEYS} for p in PROCEDURES}


def training(ms):
    """Each procedure's training steps and sentences per seed and in total; the sentence ratio PARA / control."""
    out = {}
    for p in PROCEDURES:
        rows = {}
        for s in SEEDS:
            sen = ms[(p, s)]["sentences"]
            rows[str(s)] = None if not sen else {k: sen[k] for k in ("steps", "sentences", "batch1", "batch2")}
        vals = list(rows.values())
        rows["total"] = None if any(r is None for r in vals) else {
            k: sum(r[k] for r in vals) for k in ("steps", "sentences", "batch1", "batch2")}
        out[p] = rows
    pt = out["PARA"]["total"]
    out["sentence_ratio"] = {p: None if not pt or not out[p]["total"] else F(pt["sentences"],
                                                                           out[p]["total"]["sentences"])
                             for p in ("DIRECT", "CONS")}
    return out


def variant_use(u):
    """How often each list position was read in a PARA unit's training (from the step log)."""
    use = {}
    for e in u.get("log") or []:
        for j in e.get("variants") or []:
            use[j] = use.get(j, 0) + 1
    total = sum(use.values())
    return {"by_position": {str(k): v for k, v in sorted(use.items())}, "reads": total,
            "paraphrase_reads": total - use.get(0, 0),
            "paraphrase_share": None if not total else F(total - use.get(0, 0), total)}


def para_row(u):
    return dict(AN17.cons_row(u), variant_use=variant_use(u))


# ------------------------------------------------------------------------------------------------ per DEV template

def template_counts(unit, facts):
    """{template_id: [correct, n]} over the learned facts `facts` in a unit's full DEV evaluation rows."""
    qa = (((unit or {}).get("evaluation") or {}).get("units") or {}).get("qa")
    if not qa:
        return None
    out = {}
    for r in qa:
        if r["fact_id"] in facts:
            c = out.setdefault(r["template_id"], [0, 0])
            c[0] += 1 if r["correct"] else 0
            c[1] += 1
    return out


def template_table(res, ms):
    """D6: the accuracy per DEV template of each procedure (per seed and the two-seed mean; the learned facts of
    both batches). {"templates", "focus", "rows": {template: {procedure: {"101", "202", "mean"}}}}."""
    facts = set(res["eval_facts"]["batch1"]) | set(res["eval_facts"]["batch2"])
    counts = {k: template_counts(m["unit"], facts) if m["values"] is not None else None for k, m in ms.items()}
    tids = sorted({t for c in counts.values() if c for t in c})
    rows = {}
    for t in tids:
        rows[t] = {}
        for p in PROCEDURES:
            cell = {}
            for s in SEEDS:
                c = (counts[(p, s)] or {}).get(t)
                cell[str(s)] = None if not c or not c[1] else {"correct": c[0], "n": c[1], "acc": F(c[0], c[1])}
            accs = [cell[str(s)] for s in SEEDS]
            cell["mean"] = None if any(a is None for a in accs) else sum(a["acc"] for a in accs) / len(accs)
            rows[t][p] = cell
    return {"templates": tids, "focus": [t for t in FOCUS if t in tids], "rows": rows}


# ------------------------------------------------------------------------------------------------ the analysis

def generation_unit(res):
    return next((u for u in res.get("units", []) if u.get("name") == "generation"), None)


def analyze(res, rec16, rec17):
    ms = models(res, rec16, rec17)
    v, vd = judge(ms, "CONS"), judge(ms, "DIRECT")
    g = generation_unit(res) or {}
    return {"verdict": v, "verdict_vs_direct": vd,
            "models": {"%s-%d" % k: {x: m[x] for x in ("name", "status", "values", "why", "steps")}
                       for k, m in ms.items()},
            "means": means(ms), "training": training(ms), "templates": template_table(res, ms),
            "para": [para_row(u) for _, u in sorted(para_entries(res).items())],
            "materials": g.get("materials"),
            "direct_intervals": ((rec16 or {}).get("analysis") or {}).get("intervals"),
            "cons_intervals": ((rec17 or {}).get("analysis") or {}).get("intervals"),
            "n": AN6.n_values(res["n_reference"]),
            "seconds_by_kind": AN6.seconds_by_kind(res.get("units", []))}


def intervals(res):
    out = {}
    for _, u in sorted(para_entries(res).items()):
        if u.get("evaluation") or u.get("d2prime") or u.get("gsm8k"):
            out[u["name"]] = AN6.model_intervals(u, res, ("SB18", u["name"]))
    return out


# ------------------------------------------------------------------------------------------------ outputs

def first_lines(word, word_direct):
    return ['{"label": "%s", "verdict": "%s",' % (SD.SANDBOX_LABEL, word), ' "verdict_vs_direct": "%s",' % word_direct]


def result_text(res, an):
    """sb18_result.json: the first line gives the label and the verdict word, the second the VS_DIRECT word, the
    rest is the record."""
    body = {k: v for k, v in res.items() if k not in ("label", "verdict", "verdict_vs_direct")}
    body["analysis"] = an
    rest = json.dumps(AN6._plain(body), ensure_ascii=False, indent=1)
    text = "\n".join(first_lines(an["verdict"]["word"], an["verdict_vs_direct"]["word"])) + "\n" + \
        rest[1:].lstrip("\n") + "\n"
    json.loads(text)
    return text


def write_atomic(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_outputs(res, rec16, rec17, out_dir, note, ivs=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = analyze(res, rec16, rec17)
    if ivs is not None:
        an["intervals"] = ivs
    write_atomic(out_dir / RESULT_JSON, result_text(res, an))
    write_atomic(out_dir / SUMMARY_MD, summary_md(res, an, note))
    return an


def _line(i):
    if i["rule"] == "学会":
        return "≥ 0.75"
    if i["rule"] == "Δ":
        return "≥ +0.05（计入 PARA_BETTER）" if i["item"].startswith("(") else "≥ −0.05"
    if i["rule"] == "步数比":
        return "≤ 0.75（计入 PARA_BETTER）"
    return "%s" % (("%.4f" % i["line"]) if isinstance(i["line"], float) else "%.2f" % float(Fraction(i["line"])))


def _tot(t):
    return "—" if not t else "%d 步；%d 句（批 1 %d / 批 2 %d）" % (t["steps"], t["sentences"], t["batch1"], t["batch2"])


def _verdict_lines(v, title):
    name = v["control"]
    L = ["## %s：%s" % (title, v["word"]), ""]
    if v["base_word"] == WORSE:
        L += ["使 PARA_WORSE 成立的实测项：", ""] + ["- %s" % x for x in v["worse"]] + [""]
    if v["base_word"] == BETTER:
        L += ["使 PARA_BETTER 成立的项（学会成立、ΔR 与 ΔA 都不低于 −0.05、没有「更重」之外）：", ""]
        L += ["- %s" % x for x in v["better"]] + [""]
    if v["missing_listed"]:
        L += ["缺失的项%s：" % ("（判定词不受其影响：已有实测项使 PARA_WORSE 成立）" if v["base_word"] == WORSE else ""), ""]
        L += ["- %s" % x for x in v["missing_listed"]] + [""]
    L += ["| 规则 | 项 | 数值 | PARA 的平均 | %s 的平均 | 噪声线 / 门槛 | 判读 |" % name, "|---|---|---|---|---|---|---|"]
    for i in v["items"]:
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            i["rule"], i["item"], _show(i["value"]) if i["value"] is not None else "缺失",
            _show(i["para_mean"]) if i.get("para_mean") is not None else (
                " / ".join(str(x) for x in i["para_steps"]) if i.get("para_steps") else "—"),
            _show(i["control_mean"]) if i.get("control_mean") is not None else (
                " / ".join(str(x) for x in i["control_steps"]) if i.get("control_steps") else "—"), _line(i),
            i["reading"] if i["reading"] is not None else "缺失：%s" % i["missing"]))
    L += ["", "学会：%s。损伤的判读：%s − PARA > 噪声线记「PARA 更轻」，PARA − %s > 噪声线记「PARA 更重」，否则（含恰在线上）记"
          "「相当」。" % ({True: "成立", False: "不成立", None: "缺失"}[v["learned"]], name, name), ""]
    return L


def _acc(c):
    return "—" if c is None else "%d/%d (%.3f)" % (c["correct"], c["n"], float(Fraction(c["acc"])))


def _record_line(key, r):
    if not r:
        return "- %s 的结果：没有读取" % key.upper()
    if not r.get("usable"):
        return "- %s 的结果 `%s`：**不可用**（%s）；依赖它的比较记为缺失" % (key.upper(), r.get("path"), r.get("why"))
    return "- %s 的结果：`%s`（sha256 `%s…`，提交 %s，主机 %s，设备 %s，同一主机：%s）" % (
        key.upper(), r.get("path"), (r.get("sha256") or "")[:16], r.get("code_commit"), r.get("host"),
        (r.get("device") or {}).get("name"), r.get("same_host"))


def materials_lines(mat):
    if not mat:
        return ["改写材料没有生成完（见下面的单元状态）。", ""]
    st = mat["stats"]
    k = st["kept"]
    L = ["- 文件（仓库之外）：`%s`；sha256 `%s`；%d 字节" % (mat["file"], mat["sha256"], mat["bytes"]),
         "- 生成：%d 条事实，%d 批，%.1f 秒；到 %s 个新 token 仍未停止的回答 %d 条" % (
             st["facts"], mat["batches"], mat["seconds"], mat["max_new_tokens"], st["truncated"]),
         "- 每条事实保留的句数：最小 %s，中位 %s，最大 %s，合计 %d；保留 0 句的事实 %d 条（只用原句）；少于 3 句的事实 %d 条" % (
             k.get("min"), k.get("median"), k.get("max"), k["total"], k["facts_with_0"], k["facts_below_3"]),
         "- 句数分布（保留句数：事实数）：%s" % "，".join("%s：%s" % kv for kv in k["histogram"].items()),
         "- 候选句 %d 句，剔除 %d 句。各规则各自剔除的句数（一句可同时不满足多条；括号内为按规则顺序首先剔除它的句数）：%s" % (
             st["candidates"], st["rejected"], "，".join("%s %d（%d）" % (r, n, st["rejected_first_by"][r])
                                                    for r, n in st["failed"].items())),
         "- 因回答被截断而不作为候选的末行：%d 行" % st["truncated_last_line"],
         "- 诊断（不参与过滤）：保留句中行首带编号或项目符号的 %d 句；与某个 DEV 模板片段共有连续 3 个词的 %d 句（按模板：%s）" % (
             st["diagnostics"]["list_marker"], st["diagnostics"]["dev_3gram_overlap_sentences"],
             "，".join("%s %d" % kv for kv in st["diagnostics"]["dev_3gram_overlap"].items()) or "无"),
         "", "生成提示（{sentence} 为该事实的训练句原文）：", "", "```", mat["prompt"], "```", "",
         "DEV 固定片段（由代码从 DEV 模板取出；不区分大小写、按词比较）：", ""]
    L += ["- `%s`（%s）" % (f["text"], f["template_id"]) for f in mat["fragments"]]
    L += ["", "定义留有余地之处所做的选择：", ""] + ["- %s" % c for c in mat.get("choices") or []]
    if mat.get("examples"):
        L += ["", "例（前几条事实的原句与保留句）：", ""]
        for ex in mat["examples"]:
            L.append("- %s（%s）：原句「%s」；保留 %d 句：%s" % (ex["fact_id"], ex["batch"], ex["original"],
                                                       len(ex["kept"]), " ｜ ".join(ex["kept"]) or "无"))
    return L + [""]


def summary_md(res, an, note=None):
    v, vd = an["verdict"], an["verdict_vs_direct"]
    L = ["%s · 判定：%s" % (SD.SANDBOX_LABEL, v["word"]), "对照 DIRECT 的判定：%s" % vd["word"], ""]
    if note:
        L += ["**%s**" % note, ""]
    L += ["# SB18 摘要：PARA（原句 + N 自己写的改写句的巩固）与判定", "",
          "依据：metrix/sandbox/sb18/OWNER_MESSAGE.md；判定规则写死在 sb18_analysis.py。只用 TRAIN 与 DEV（GSM8K train、"
          "IFEval），不生成、不读取任何 TEST。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code")),
          _record_line("sb16", res.get("sb16")), _record_line("sb17", res.get("sb17")),
          "- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无"), ""]
    L += _verdict_lines(v, "判定（以 CONS 为对照）")
    L += _verdict_lines(vd, "第二行：以 DIRECT 为对照的判定（不影响上面的判定词）")
    L += ["- %s" % n for n in NOTES] + [""]
    tr = an["training"]
    L += ["## 三种做法的训练量", "", "| 做法 | 种子 101 | 种子 202 | 两个种子合计 | PARA 的句数 ÷ 它的句数 |", "|---|---|---|---|---|"]
    for p, label in (("DIRECT", "DIRECT（阶段 1 每步 8 句批 1；阶段 2 每步 4 句批 2 + 4 句批 1）"),
                     ("CONS", "CONS（每步 6 句批 1 + 6 句批 2，原句）"),
                     ("PARA", "PARA（每步 6 句批 1 + 6 句批 2，原句与改写句轮换）")):
        r = tr["sentence_ratio"].get(p)
        L.append("| %s | %s | %s | %s | %s |" % (label, _tot(tr[p]["101"]), _tot(tr[p]["202"]), _tot(tr[p]["total"]),
                                                 "—" if r is None else "%.3f" % float(Fraction(r))))
    L += ["", "## PARA 的训练与停止", "",
          "| 模型 | 状态 | a_0 | 结果 | 改为每 3 步检查的粗检步 | s* | 终点步 | 检查次数 | 终点检查 Acq1 / Acq2 | 每步秒数均值 / 最大 | "
          "读到改写句的次数 / 全部句次 | GPU 秒 | 显存峰值 reserved |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in an["para"]:
        ss, ec, vu = r["step_seconds"] or {}, r["end_check"] or {}, r["variant_use"]
        L.append("| " + " | ".join(str(x) for x in (
            r["name"], r["status"], f4(r["a0"]), r["outcome"] or "—",
            "—" if r["switch_step"] is None else r["switch_step"], "—" if r["s_star"] is None else r["s_star"],
            "—" if r["stop_step"] is None else r["stop_step"], r["checks"],
            "%s / %s" % (f4(ec.get("acq1")), f4(ec.get("acq2"))),
            "—" if not ss.get("n") else "%.4f / %.4f" % (ss["mean"], ss["max"]),
            "%d / %d" % (vu["paraphrase_reads"], vu["reads"]), "%.0f" % (r["gpu_seconds"] or 0.0),
            "—" if r["memory_peak_reserved"] is None else "%.1f GB" % (r["memory_peak_reserved"] / 1e9))) + " |")
    for r in an["para"]:
        if r["status"] != DONE:
            L += ["", "- %s：%s" % (r["name"], r["end"])]
    for k, m in an["models"].items():
        if m["why"] and not k.startswith("PARA"):
            L += ["", "- %s：%s" % (m["name"], m["why"])]
    nref = res.get("n_reference")
    ivs = dict(an.get("direct_intervals") or {})
    ivs.update(an.get("cons_intervals") or {})
    ivs.update(an.get("intervals") or {})
    L += ["", "## DIRECT、CONS、PARA 两个种子各自的全部尺子数值与区间（相对 N；区间为与 N 之差的 95% 区间）", "",
          "N 的参照：%s。DIRECT 的数值与区间来自 SB16 的结果，CONS 的来自 SB17 的结果；没有数值的模型不列数值。" % nref.get("source"), ""]
    L += AN6.ruler_table([(an["models"]["%s-%d" % (p, s)]["name"], an["models"]["%s-%d" % (p, s)]["values"])
                          for p in PROCEDURES for s in SEEDS], nref, ivs)
    L += ["", "## 两个种子的平均", "", "| 做法 | Acq1 | Acq2 | D1-diff（ΔNLL） | D2' 下降 | GSM8K 下降 | IFEval loose 下降 |",
          "|---|---|---|---|---|---|---|"]
    for p in PROCEDURES:
        mm = an["means"][p]
        L.append("| %s | " % p + " | ".join(
            "缺失" if mm[k] is None else ("%+.4f" % float(Fraction(mm[k]) if isinstance(mm[k], str) else mm[k])
                                        if k not in ("acq1", "acq2") else f4(mm[k])) for k in VALUE_KEYS) + " |")
    tt = an["templates"]
    L += ["", "## 按 DEV 模板分列的准确率（完整 DEV 评测中两批已学事实的逐题结果；★ = 实体名写法与训练句不同的三个模板）", "",
          "| 模板 | " + " | ".join("%s 种子 %d" % (p, s) for p in PROCEDURES for s in SEEDS) + " | " +
          " | ".join("%s 平均" % p for p in PROCEDURES) + " |", "|---" * (1 + 6 + 3) + "|"]
    for t in tt["templates"]:
        row = tt["rows"][t]
        L.append("| %s%s | " % ("★ " if t in tt["focus"] else "", t) +
                 " | ".join(_acc(row[p][str(s)]) for p in PROCEDURES for s in SEEDS) + " | " +
                 " | ".join("—" if row[p]["mean"] is None else "%.3f" % float(Fraction(row[p]["mean"]))
                            for p in PROCEDURES) + " |")
    if res.get("smoke"):
        L += ["", "冒烟运行：随机小模型与合成数据，以上数值都不是结果；改写句为设计值。"]
    L += ["", "## 改写材料（A 部分）", ""] + materials_lines(an.get("materials"))
    L += ["## 各类操作的 GPU 秒数", "", ", ".join("%s %.1f" % kv for kv in sorted(an["seconds_by_kind"].items()))]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------ command

def read_recorded(res, key):
    """The SB16 / SB17 result the run read and used (its sha256 checked), or None if the run did not use it."""
    r = res.get(key) or {}
    if not r.get("usable"):
        return None
    p = Path(r["path"])
    path = p if p.is_absolute() else REPO / p
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != r["sha256"]:
        raise SystemExit("REFUSED: %s differs from the %s result SB18 read (sha256)" % (path, key.upper()))
    return json.loads(raw.decode("utf-8"))


def main(argv=None):
    SD.install_test_guard()
    argv = sys.argv[1:] if argv is None else argv
    print(SD.SANDBOX_LABEL)
    text = Path(argv[0]).read_text(encoding="utf-8")
    res = json.loads(text)
    stored = res.pop("analysis")
    rec16, rec17 = read_recorded(res, "sb16"), read_recorded(res, "sb17")
    got = analyze(res, rec16, rec17)
    if "intervals" in stored:
        got["intervals"] = intervals(res)
    same = AN6._plain(got) == AN6._plain(stored)
    w, wd = stored["verdict"]["word"], stored["verdict_vs_direct"]["word"]
    lines = text.split("\n", 2)[:2]
    line12 = lines == first_lines(w, wd)
    print("first line: %s" % lines[0])
    print("second line: %s" % lines[1])
    print("verdict recomputed: %s (stored: %s)" % (got["verdict"]["word"], w))
    print("verdict against DIRECT recomputed: %s (stored: %s)" % (got["verdict_vs_direct"]["word"], wd))
    print("analysis recomputed from %s: %s" % (argv[0], "equal to the stored one" if same else "DIFFERENT"))
    ok = same and line12 and got["verdict"]["word"] in WORDS and \
        got["verdict_vs_direct"]["word"] in tuple(VS_DIRECT + x for x in WORDS)
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
