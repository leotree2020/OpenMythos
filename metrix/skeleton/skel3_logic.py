"""SANDBOX：不是证据

SKEL-3 (metrix/skeleton/OWNER_MESSAGE_3.md; README.md section 11): the fixed numbers of the run, the reading lines
and the verdict words. Nothing here loads a model, a tokenizer or a data file, and torch is not imported: the lines
can be read and tested without them. The clock is base4b's (base4b_logic.Clock: started once by `run`, kept in
<work>/clock.json).

A. base and recipe (written here, compared at run time with base4b_logic and E2B's frozen contract):
  base        Qwen/Qwen3-4B @ 1cfa9a7208912126459214e8b04321603b3df60c (base4b_logic.MODEL_REPO / MODEL_REVISION);
  recipe      base4b's recipe B (gradient checkpointing + bitsandbytes 0.51.0 AdamW8bit; the step of E2B's F-rep4:
              float32 master weights, bf16 autocast, 8 sentences a step, peak learning rate 3e-05, warmup 30,
              gradient clipping 1.0, seed 101), ONE stage: the 84 training sentences of
              metrix/specialist/exam_v1/data/train_rules.jsonl, 8 a step, in the order of E2B's stream of the seed
              (STREAM_KEY), round after round; no stage 2, no replay, no Acq scoring, no stop rule;
  checkpoints 40, 80, 120 steps (CHECKPOINTS); training ends after step 120. Light checks at 40 and 80 (LIGHT).

C. the reading lines (not to be changed on the day of the run):
  C1 gain     against base (a) of the same run: a difference >= 0.07 on one type's 120 questions or >= 0.04 on all
              360 is 「有增益」, below it 「分不出」 (per scope; base_select's resolution lines). A checkpoint HAS A
              GAIN when at least one scope (LAYER, CONFLICT, MATCH, ALL) reads 「有增益」; the scopes are listed.
  C2 damage   E2B's noise lines carried over: D1-diff 0.0555 (NLL above base4b's reference NLL 3.0678612525822118),
              D2' 0.03, GSM8K 0.05, IFEval loose 0.06 (accuracy below base4b's N baseline 17/25, 93/100, 113/150 =
              the message's 0.68, 0.93, 0.753). A ruler whose worsening is ABOVE its line (strictly) is damaged.
  C3 words    per checkpoint MODULE_GAIN_NO_DAMAGE / MODULE_GAIN_WITH_DAMAGE (the damaged rulers listed) /
              MODULE_NO_GAIN, with the suffix _LIGHT at 40 and 80 (D2' is their only ruler); rag: RAG_GAIN /
              RAG_NO_GAIN.
  C4 delta    taken off = N and hung on again = trained, both hold: DELTA_OK_4B; otherwise DELTA_FAIL_4B.
A word that cannot be given because something was not measured is None with the missing items in `incomplete`
(MODULE_NO_GAIN needs only the exam; the two GAIN words need every ruler of the checkpoint). DELTA_FAIL_4B with a
non-empty `incomplete` means "not shown", not a measured failure (as base4b's NOT_TRAINABLE).
"""
import os
import sys
import threading
from fractions import Fraction
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_BASE4B = _HERE.parent / "base4b"
if str(_BASE4B) not in sys.path:
    sys.path.insert(0, str(_BASE4B))

import base4b_logic as L                     # noqa: E402  (the 4B, recipe B, the clock, Stop, dump, operation)

LABEL = L.LABEL
Stop, Clock, dump, gb, operation = L.Stop, L.Clock, L.dump, L.gb, L.operation
SOFT_SECONDS, HARD_SECONDS, HARD_EXIT = L.SOFT_SECONDS, L.HARD_SECONDS, L.HARD_EXIT          # B6: 55 and 60 minutes
DONE, ERROR, RUNNING, NOT_RUN, OOM = L.DONE, L.ERROR, L.RUNNING, L.NOT_RUN, L.OOM

# ---- A
MODEL_REPO, MODEL_REVISION, MODEL_KEY = L.MODEL_REPO, L.MODEL_REVISION, L.MODEL_KEY
MODEL_PARAMETERS = 4_022_468_096             # base_select's and base4b's record of the 4B (checked at run time)
RECIPE_KEY = "B"
SEED = 101
PER_STEP = 8
STEPS = 120
CHECKPOINTS = (40, 80, 120)
LIGHT = (40, 80)
N_SENTENCES = 84
STREAM_KEY = "stage1"                        # E2B's stream 'e2:stage1:order:<k>' of the seed, over 84 rows
E2B_STAGE = "F-stage1"                       # the E2B stage whose configuration (F) and parts (("stage1", 8),) it is
STAGE_NAME = "SKEL3-rules"
CUBLAS = ":4096:8"                           # B7
RECIPE = dict(L.RECIPES[RECIPE_KEY], name="SKEL-3 = base4b recipe B, one stage",
              stage={"e2b_stage_configuration": E2B_STAGE, "parts": [[STREAM_KEY, PER_STEP]], "start": "N",
                     "sentences": "metrix/specialist/exam_v1/data/train_rules.jsonl (84 rows, file order = row "
                                  "number)",
                     "order": "E2B's stream of the seed: the permutations P_k = rng_rule(101, 'e2:stage1:order:<k>')"
                              ".shuffle(range(84)), k = 1, 2, ..., joined; step s takes its positions 8 (s - 1) .. "
                              "8 s - 1 (every sentence once per round of 84; a step may span two rounds)"},
              steps=STEPS, checkpoints=list(CHECKPOINTS), light_checks=list(LIGHT),
              checks_and_stop_rule="none (no Acq scoring, no stop rule: all 120 steps)")
for _k in ("stage1", "stage2", "steps_per_stage"):
    RECIPE.pop(_k)

# ---- B
SEG_BASE, SEG_RAG, SEG_TRAIN, SEG_DELTA, SEG_MODULE = "base", "rag", "train", "delta", "module"
SEGMENTS = (SEG_BASE, SEG_RAG, SEG_TRAIN, SEG_DELTA, SEG_MODULE)
BASE_MISMATCH, RAG_MISMATCH = "BASE_MISMATCH", "RAG_MISMATCH"
DELTA_BYTES = MODEL_PARAMETERS * 4           # one int32 per value: 16,089,872,384 bytes
DISK_MARGIN = 10 ** 9
DISK_NEEDED = 2 * DELTA_BYTES + DISK_MARGIN  # B4: 2 x 4,022,468,096 x 4 + 10^9 = 33,179,744,768 bytes

# ---- C
TYPES = ("LAYER", "CONFLICT", "MATCH")
SCOPES = TYPES + ("ALL",)
N_PER_TYPE, N_QUESTIONS = 120, 360
GAIN_LINES = {"type": Fraction(7, 100), "all": Fraction(4, 100)}
HAS_GAIN, NO_GAIN = "有增益", "分不出"
REFERENCE_NLL = 3.0678612525822118           # base4b's N: D1-diff reference NLL (results/n_baseline.json)
N_BASELINE = {"d2prime": Fraction(17, 25), "gsm8k": Fraction(93, 100), "ifeval_loose": Fraction(113, 150)}
N_BASELINE_MESSAGE = {"d2prime": "0.68", "gsm8k": "0.93", "ifeval_loose": "0.753"}
NOISE_LINES = {"d1_diff": Fraction("0.0555"), "d2prime": Fraction("0.03"), "gsm8k": Fraction("0.05"),
               "ifeval_loose": Fraction("0.06")}
NOISE_NOTE = L.NOISE_NOTE
RULER_NAMES = {"d1_diff": "D1-diff", "d2prime": "D2'", "gsm8k": "GSM8K", "ifeval_loose": "IFEval loose"}
RULERS_FULL = ("d1_diff", "d2prime", "gsm8k", "ifeval_loose")
RULERS_LIGHT = ("d2prime",)
MODULE_GAIN_NO_DAMAGE, MODULE_GAIN_WITH_DAMAGE, MODULE_NO_GAIN = ("MODULE_GAIN_NO_DAMAGE", "MODULE_GAIN_WITH_DAMAGE",
                                                                  "MODULE_NO_GAIN")
LIGHT_SUFFIX = "_LIGHT"
RAG_GAIN, RAG_NO_GAIN = "RAG_GAIN", "RAG_NO_GAIN"
DELTA_OK, DELTA_FAIL = "DELTA_OK_4B", "DELTA_FAIL_4B"
DELTA_CHECKS = (("detached_equals_n", "taken off after the difference is made: state_sha256 equals N's"),
                ("reattached_equals_trained", "the file hung on again by open_mode('module'): state_sha256 equals "
                                              "the trained model's"))
CLOSED_CHECK = "closed_equals_n"             # segment module: taken off after the full check, equals N's


def rulers_of(step):
    return RULERS_LIGHT if step in LIGHT else RULERS_FULL


def as_fraction(x):
    """A Fraction from a Fraction, an int or the 'p/q' string the result files hold (never from a float)."""
    if isinstance(x, bool) or isinstance(x, float):
        raise Stop("an exact value is expected, got %r" % (x,))
    return Fraction(x)


# ------------------------------------------------------------------------------------------------ C1: the exam

def exam_cells(rows):
    """{scope: {"n", "correct", "ties"}} of one scoring's per-question rows ({"type", "correct", "choice"}), for
    LAYER, CONFLICT, MATCH and ALL."""
    out = {}
    for scope in SCOPES:
        rs = [r for r in rows if scope == "ALL" or r["type"] == scope]
        out[scope] = {"n": len(rs), "correct": sum(1 for r in rs if r["correct"]),
                      "ties": sum(1 for r in rs if r["choice"] == "tie")}
    return out


def accuracy(cell):
    return Fraction(cell["correct"], cell["n"])


def gain_record(base, other):
    """C1 for one scoring against base (a): per scope the two accuracies, the difference, the line and the reading;
    "has_gain": at least one scope reads 「有增益」; "scopes_with_gain". `base`, `other`: exam_cells. A difference
    at or below minus the line is listed in "scopes_lower" (reported; the reading stays 「分不出」)."""
    scopes, gained, lower = {}, [], []
    for scope in SCOPES:
        b, o = base[scope], other[scope]
        if b["n"] != o["n"] or not b["n"]:
            raise Stop("scope %s: %d and %d questions cannot be compared" % (scope, b["n"], o["n"]))
        line = GAIN_LINES["all" if scope == "ALL" else "type"]
        d = accuracy(o) - accuracy(b)
        scopes[scope] = {"n": b["n"], "base": accuracy(b), "value": accuracy(o), "difference": d, "line": line,
                         "reading": HAS_GAIN if d >= line else NO_GAIN}
        if d >= line:
            gained.append(scope)
        if d <= -line:
            lower.append(scope)
    return {"scopes": scopes, "has_gain": bool(gained), "scopes_with_gain": gained, "scopes_lower": lower}


# ------------------------------------------------------------------------------------------------ C2: the rulers

def damage_record(values, wanted):
    """C2 for the rulers `wanted` (keys of RULER_NAMES). `values`: {"d1_diff": the D1-diff NLL level (float),
    "d2prime" / "gsm8k" / "ifeval_loose": accuracy (exact)}; a missing key or None = not measured. Per ruler: the
    start (base4b's N), the value, the worsening (D1-diff: NLL - reference; the others: N's accuracy - accuracy),
    the line and "damaged" (worsening > line, strictly). Returns {"rulers", "damaged": [keys], "missing": [keys]}."""
    out, damaged, missing = {}, [], []
    for k in wanted:
        v = (values or {}).get(k)
        if v is None:
            missing.append(k)
            continue
        if k == "d1_diff":
            start, value = REFERENCE_NLL, float(v)
            worse = value - start
            bad = worse > float(NOISE_LINES[k])
        else:
            start, value = N_BASELINE[k], as_fraction(v)
            worse = start - value
            bad = worse > NOISE_LINES[k]
        out[k] = {"name": RULER_NAMES[k], "start": start, "value": value, "worsening": worse,
                  "line": NOISE_LINES[k] if k != "d1_diff" else float(NOISE_LINES[k]), "damaged": bad}
        if bad:
            damaged.append(k)
    return {"rulers": out, "damaged": damaged, "missing": missing, "noise_lines_note": NOISE_NOTE}


# ------------------------------------------------------------------------------------------------ C3, C4: the words

def checkpoint_verdict(step, gain, damage):
    """C3 for one checkpoint. `gain`: gain_record or None (the exam of the checkpoint or of base was not scored);
    `damage`: damage_record for rulers_of(step). {"step", "light", "word", "shown", "damaged", "incomplete"}."""
    light = step in LIGHT
    suffix = LIGHT_SUFFIX if light else ""
    out = {"step": step, "light": light, "word": None, "shown": None, "damaged": [], "incomplete": []}
    if gain is None:
        out["incomplete"].append("exam (a) of step %d or of base" % step)
        return out
    out["scopes_with_gain"] = list(gain["scopes_with_gain"])
    out["damaged"] = [RULER_NAMES[k] for k in damage["damaged"]]
    if not gain["has_gain"]:
        out["word"] = out["shown"] = MODULE_NO_GAIN + suffix
        return out
    if damage["missing"]:
        out["incomplete"] += ["%s at step %d" % (RULER_NAMES[k], step) for k in damage["missing"]]
        return out
    if damage["damaged"]:
        out["word"] = MODULE_GAIN_WITH_DAMAGE + suffix
        out["shown"] = "%s (%s)" % (out["word"], ", ".join(out["damaged"]))
    else:
        out["word"] = out["shown"] = MODULE_GAIN_NO_DAMAGE + suffix
    return out


def rag_verdict(gain):
    out = {"word": None, "incomplete": []}
    if gain is None:
        out["incomplete"].append("exam (c) of rag or exam (a) of base")
        return out
    out["scopes_with_gain"] = list(gain["scopes_with_gain"])
    out["word"] = RAG_GAIN if gain["has_gain"] else RAG_NO_GAIN
    return out


def delta_verdict(checks, closed=None):
    """C4. `checks`: {"detached_equals_n", "reattached_equals_trained"} (True / False / None = not measured);
    `closed`: segment module's check after the full check (None = not reached; False fails "taken off = N")."""
    failed = [k for k, _ in DELTA_CHECKS if (checks or {}).get(k) is False]
    missing = [k for k, _ in DELTA_CHECKS if (checks or {}).get(k) is None]
    if closed is False:
        failed.append(CLOSED_CHECK)
    ok = not failed and not missing
    return {"word": DELTA_OK if ok else DELTA_FAIL, "failed": failed, "incomplete": missing,
            "checks": {k: (checks or {}).get(k) for k, _ in DELTA_CHECKS}, CLOSED_CHECK: closed}


def _cells(rec):
    return ((rec or {}).get("exam") or {}).get("cells")


def verdicts(segments):
    """Every word of the run from the segment records (also from a result file read back: exact values are 'p/q'
    strings there). {"module": {"40", "80", "120"}, "rag", "delta", "base_mismatch", "rag_mismatch", "gains",
    "damage"}."""
    base = _cells(segments.get(SEG_BASE))
    train, module = segments.get(SEG_TRAIN) or {}, segments.get(SEG_MODULE) or {}
    points = {str(s): (train.get("checkpoints") or {}).get(str(s)) for s in LIGHT}
    points[str(STEPS)] = module if module.get("exam") or module.get("rulers") else None
    out = {"module": {}, "gains": {}, "damage": {}}
    for step in CHECKPOINTS:
        rec = points[str(step)]
        cells = _cells(rec)
        gain = gain_record(base, cells) if base and cells else None
        dmg = damage_record((rec or {}).get("rulers"), rulers_of(step))
        out["module"][str(step)] = checkpoint_verdict(step, gain, dmg)
        out["gains"][str(step)], out["damage"][str(step)] = gain, dmg
    rag = _cells(segments.get(SEG_RAG))
    gain = gain_record(base, rag) if base and rag else None
    out["rag"], out["gains"]["rag"] = rag_verdict(gain), gain
    out["delta"] = delta_verdict((segments.get(SEG_DELTA) or {}).get("checks"),
                                 (module.get("checks") or {}).get(CLOSED_CHECK))
    bm = ((segments.get(SEG_BASE) or {}).get("compare") or {}).get("equal")
    rm = ((segments.get(SEG_RAG) or {}).get("retrieval") or {}).get("equal")
    out["base_mismatch"] = None if bm is None else (None if bm else BASE_MISMATCH)
    out["rag_mismatch"] = None if rm is None else (None if rm else RAG_MISMATCH)
    out["marks"] = [m for m in (out["base_mismatch"], out["rag_mismatch"]) if m]
    return out


def lines_record():
    """The lines as the result file states them."""
    return {"gain": {"one_type_120": str(GAIN_LINES["type"]), "all_360": str(GAIN_LINES["all"]),
                     "against": "base (a) of the same run", "readings": [HAS_GAIN, NO_GAIN],
                     "checkpoint_has_gain": "at least one of LAYER, CONFLICT, MATCH, ALL reads 有增益"},
            "damage": {"noise_lines": {RULER_NAMES[k]: float(v) for k, v in NOISE_LINES.items()},
                       "start": dict({"D1-diff reference NLL": REFERENCE_NLL},
                                     **{RULER_NAMES[k]: str(v) for k, v in N_BASELINE.items()}),
                       "start_in_the_message": dict(N_BASELINE_MESSAGE), "rule": "worsening > line (strictly)",
                       "note": NOISE_NOTE},
            "words": {"module": [MODULE_GAIN_NO_DAMAGE, MODULE_GAIN_WITH_DAMAGE, MODULE_NO_GAIN],
                      "light_suffix": LIGHT_SUFFIX, "rag": [RAG_GAIN, RAG_NO_GAIN], "delta": [DELTA_OK, DELTA_FAIL],
                      "marks": [BASE_MISMATCH, RAG_MISMATCH]},
            "checkpoints": list(CHECKPOINTS), "light_checks": list(LIGHT),
            "no_new_segment_after_seconds": SOFT_SECONDS, "hard_stop_seconds": HARD_SECONDS,
            "disk_needed_bytes": DISK_NEEDED}


# ------------------------------------------------------------------------------------------------ B6: the clock

def start_watchdog(clock, exit_fn=os._exit):
    """The hard stop at 60 minutes: the process ends with exit code 3; what was written before stays."""
    def fire():
        sys.stderr.write("\nSKEL-3: GPU clock reached %d s: hard stop (exit %d)\n" % (HARD_SECONDS, HARD_EXIT))
        sys.stderr.flush()
        exit_fn(HARD_EXIT)
    t = threading.Timer(max(0.0, HARD_SECONDS - clock.elapsed()), fire)
    t.daemon = True
    t.start()
    return t


# ------------------------------------------------------------------------------------------------ the summary

def _num(x, digits=4):
    if x is None:
        return "—"
    return ("%%.%df" % digits) % float(Fraction(x) if isinstance(x, str) else x)


def summary_md(res, note=None):
    """skel3_summary.md from the result record as written (exact values are 'p/q' strings). Numbers and the words
    only: no recommendation."""
    v, segs = res["verdicts"], res["segments"]
    out = [LABEL, ""]
    if note:
        out += [note, ""]
    out += ["# SKEL-3 结果摘要（由 run_skel3.py 写出；数值见 skel3_result.json）", "",
            "- 底座：%s @ %s；配方：%s；训练 %d 步，检查点 %s" % (
                MODEL_REPO, MODEL_REVISION, res["recipe"]["name"], STEPS, "、".join(str(s) for s in CHECKPOINTS)),
            "- 提交：%s；主机：%s；设备：%s；GPU 时钟 %s 秒" % (
                res.get("run_commit"), res.get("hostname"), (res.get("device") or {}).get("name"),
                _num(res.get("gpu_clock_seconds"), 0)), "",
            "## 各段", "", "| 段 | 状态 | 说明 |", "|---|---|---|"]
    out += ["| %s | %s | %s |" % (k, segs[k]["status"], str(segs[k].get("why", "")).replace("|", "/").replace(
        "\n", " ")) for k in SEGMENTS]
    out += ["", "## 判定词", ""]
    for step in CHECKPOINTS:
        m = v["module"][str(step)]
        out.append("- module %d 步：%s%s" % (step, m["shown"] or "（没有判定词）", "" if not m["incomplete"] else
                                            "；未测：%s" % "；".join(m["incomplete"])))
    out.append("- rag：%s%s" % (v["rag"]["word"] or "（没有判定词）", "" if not v["rag"]["incomplete"] else
                               "；未测：%s" % "；".join(v["rag"]["incomplete"])))
    d = v["delta"]
    out.append("- 骨架机械项：%s%s%s" % (d["word"], "" if not d["failed"] else "；不成立：%s" % "、".join(d["failed"]),
                                    "" if not d["incomplete"] else "；未测：%s" % "、".join(d["incomplete"])))
    out.append("- 标记：%s" % ("、".join(v["marks"]) or "无"))
    out += ["", "## 考题（exam_v1 DEV 360 题；与本次运行的 base (a) 比；线：单类 %s、全部 %s）" % (
        _num(GAIN_LINES["type"], 2), _num(GAIN_LINES["all"], 2)), "",
            "| 谁 | 提示 | %s |" % " | ".join(SCOPES), "|---|---|%s" % ("---|" * len(SCOPES))]
    base = ((segs[SEG_BASE].get("exam") or {}).get("cells"))
    if base:
        out.append("| base | (a) | %s |" % " | ".join("%d/%d = %s" % (base[s]["correct"], base[s]["n"], _num(
            Fraction(base[s]["correct"], base[s]["n"]))) for s in SCOPES))
    for who, kind, key in (("rag", "(c)", "rag"),) + tuple(("module %d 步" % s, "(a)", str(s)) for s in CHECKPOINTS):
        g = v["gains"].get(key)
        if g:
            out.append("| %s | %s | %s |" % (who, kind, " | ".join("%s（%s%s，%s）" % (
                _num(g["scopes"][s]["value"]), "+" if Fraction(g["scopes"][s]["difference"]) >= 0 else "",
                _num(g["scopes"][s]["difference"]), g["scopes"][s]["reading"]) for s in SCOPES)))
    out += ["", "## 尺子（起点 = base4b 的 N 基线；下降超过噪声线为有损伤；%s）" % NOISE_NOTE, "",
            "| 检查点 | 尺子 | 起点 | 数值 | 变差 | 线 | 有损伤 |", "|---|---|---|---|---|---|---|"]
    for step in CHECKPOINTS:
        for k, r in ((v["damage"].get(str(step)) or {}).get("rulers") or {}).items():
            out.append("| %d | %s | %s | %s | %s | %s | %s |" % (step, r["name"], _num(r["start"]), _num(r["value"]),
                                                                 _num(r["worsening"]), _num(r["line"]),
                                                                 "是" if r["damaged"] else "否"))
    df = segs[SEG_DELTA].get("delta_file")
    if df:
        out += ["", "## 差量文件", "", "- 路径（仓库外）：%s" % df["path"], "- 字节数：%d；sha256：%s" % (
            df["bytes"], df.get("sha256")), "- 值的个数：%d；改变的值：%d" % (df["values"], df["changed_values"])]
    out += ["", "每题记录：exam_<谁>.jsonl；每步 loss：train_loss.jsonl；尺子逐项：rulers_<谁>.json。", ""]
    return "\n".join(out)
