"""SANDBOX：不是证据

SB14 analysis and the verdict of metrix/sandbox/sb14/OWNER_MESSAGE.md part E (written here: verdict). Reads the SB14
entries run_sb14.py writes and, read only, SB13's result (the stage-1 models, N's reference values: SB4's N, SB12's
selection), SB12's result (only for the NO_CONFIG wrap-up), SB4's result (the thresholds' recomputation, the
side-by-side rows), SB6's and SB7's results (DIET, side by side), E2B's formal F-rep4 records and E2B's RAG DEV record
(side by side). Nothing here reads a TEST file (sb4_data's TEST guard; the RAG record is allowed by
grow_run.allow_rag_record).

The four models: stage-1 end of seeds 101 and 202 (SB13 GROW2-s1-<seed>, measured at its stop) and stage-2 end of
seeds 101 and 202 (SB14 GROW2-<seed>). Their rulers (sb6_analysis.model_values): Acq1, Acq2 (E2B's full DEV
evaluation), D1-diff (delta NLL against N's DEV units), the drops N - model of D2' (method 4), GSM8K and IFEval loose
(N: SB4's values).

The verdict (E; the thresholds are SB7's and SB11's, and sb7_analysis.verdict is reused unchanged for E1 and E2):
  B  SB12 selected a configuration (SELECTED). NO_CONFIG: not satisfied (SB13 and SB14 are not run: GROW2_FAIL);
     INCOMPLETE (no qualified configuration and some configuration without a result): missing.
  E1 (learning, per seed): SB13's stage-1 outcome is REACHED or COARSE_JUMP; the stage-2 end's full evaluation has
     Acq2 >= 0.75 and Acq1 >= 0.75.
  E2 (damage; stage-1 end and stage-2 end judged separately; relative to SB4's N): for each of D1-diff <= +0.0555,
     D2' drop <= 0.03, GSM8K drop <= 0.05, IFEval loose drop <= 0.06: the mean over the two seeds <= the threshold,
     and every seed <= 2 x the threshold (each its own item).
  E3: every item satisfied -> GROW2_PASS; some measured item not satisfied, or SB12 NO_CONFIG -> GROW2_FAIL (the
     unsatisfied items listed; missing items listed too); nothing unsatisfied but something missing (a unit cut by
     the time rules or NOT_RUN, SB13's file missing, its sha256 / tables_sha256 / dictionary_sha256 or the loaded
     tables' scoring different from SB13's record) -> INVALID (the missing items listed).
The first line of sb14_result.json and of sb14_summary.md gives the verdict word.

  python metrix/sandbox/sb14/sb14_analysis.py metrix/sandbox/sb14/results/sb14_result.json
      recomputes the analysis, the intervals and the verdict from the JSON (and SB13's or SB12's result, whose sha256
      must equal the recorded one) and compares them with the stored ones (PASS if equal)
  python metrix/sandbox/sb14/sb14_analysis.py --no-config metrix/sandbox/sb12/results/sb12_result.json
      SB12 selected no configuration (NO_CONFIG): writes metrix/sandbox/sb14/results/sb14_result.json and
      sb14_summary.md with GROW2_FAIL (CPU only; SB12's result must be the A100 result committed and pushed as it is;
      refused if either output exists). --out DIR: another output directory (tests; a smoke SB12 result only there).
"""
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

_HERE = Path(__file__).resolve().parent
for _p in (_HERE, _HERE.parent / "sb12", _HERE.parent / "sb13", _HERE.parent / "sb11", _HERE.parent / "sb10",
           _HERE.parent / "sb7", _HERE.parent / "sb6", _HERE.parent / "sb5"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb12_analysis as AN12                # noqa: E402  (puts sb9, sb6, sb4, sb3 and metrix/e2b/src on sys.path)
import sb13_analysis as AN13                # noqa: E402
import sb7_analysis as AN7                  # noqa: E402
import sb11_analysis as AN11                # noqa: E402  (read only: the side-by-side rows of DIET and RAG)

AN6, SD = AN12.AN6, AN12.SD
REPO = SD.REPO_ROOT
RESULT_JSON, SUMMARY_MD = "sb14_result.json", "sb14_summary.md"
RESULTS_DIR = _HERE / "results"
PASS, FAIL, INVALID = "GROW2_PASS", "GROW2_FAIL", "INVALID"
RULE_OF_SB7 = {"D2": "E1", "D3": "E2"}
STAGE_TEXT = {AN7.STAGES[0][1]: "阶段 1 终点（SB13）", AN7.STAGES[1][1]: "阶段 2 终点（SB14）"}
TABLES_MISSING, TABLES_MISMATCH = "TABLES_MISSING", "TABLES_MISMATCH"
ZERO_STEPS = "ZERO_STEPS"
SEEDS = AN7.SEEDS
S1_PREFIX, S2_PREFIX = AN13.PREFIX, "GROW2-"
frac, f4 = AN6.frac, AN6.f4
write_atomic = AN12.write_atomic


# ------------------------------------------------------------------------------------------------ the verdict

def _relabel(item):
    text = item["item"]
    for old, new in STAGE_TEXT.items():
        text = text.replace(old, new)
    missing = item["missing"]
    if missing is not None:
        missing = missing.replace("SB6 阶段 1", "SB13 阶段 1")
    return dict(item, rule=RULE_OF_SB7[item["rule"]], item=text, missing=missing)


def sb12_item(word):
    """Part B / E3: SB12 selected a configuration."""
    ok = None if word in (None, AN12.INCOMPLETE) else word == AN12.SELECTED
    return {"rule": "B", "item": "SB12：选出合格配置（%s）" % AN12.SELECTED, "value": word or "缺失",
            "threshold": AN12.SELECTED, "satisfied": ok,
            "missing": None if ok is not None else ("SB12 没有合格配置且有配置没有结果（%s）" % word if word
                                                    else "SB12 的记录缺失")}


def verdict(values, outcomes, why, sb12_word):
    """OWNER_MESSAGE.md E (module docstring). values / outcomes / why as sb7_analysis.verdict (outcomes: SB13's
    stage-1 outcomes); sb12_word: SB12's selection word. Returns {"word", "items", "failed", "missing", "listed",
    "missing_listed", "sb7_word"}."""
    v7 = AN7.verdict(values, outcomes, why)
    items = [sb12_item(sb12_word)] + [_relabel(i) for i in v7["items"]]
    failed = [i for i in items if i["satisfied"] is False]
    missing = [i for i in items if i["satisfied"] is None]
    word = FAIL if failed else (INVALID if missing else PASS)
    listed = (["%s = %s" % (i["item"], AN7._show(i["value"])) for i in failed] if failed else
              ["%s（%s）" % (i["item"], i["missing"]) for i in missing])
    return {"word": word, "items": items, "failed": len(failed), "missing": len(missing), "listed": listed,
            "missing_listed": ["%s（%s）" % (i["item"], i["missing"]) for i in missing], "sb7_word": v7["word"]}


# ------------------------------------------------------------------------------------------------ the models

def stage2_entries(res):
    return {int(u["name"].rsplit("-", 1)[1]): u for u in res.get("units", [])
            if str(u.get("name", "")).startswith(S2_PREFIX) and not u["name"].startswith(S1_PREFIX)}


def stage1_entries(rec13):
    return {int(u["name"].rsplit("-", 1)[1]): u for u in AN13.seed_entries(rec13 or {})}


def _why(entry, what):
    if entry is None:
        return "%s：无记录" % what
    return "%s：%s（%s；已完成：%s）" % (what, entry.get("status"), entry.get("end"),
                                     ", ".join(entry.get("parts_done") or []) or "无")


def sb12_word(res):
    return ((res.get("sb12") or {}).get("selection") or {}).get("word")


def models(res, rec13):
    """{(stage, seed): {"name", "source", "entry", "values", "why"}} of the four models."""
    nref = res.get("n_reference")
    out = {}
    e1, e2 = stage1_entries(rec13), stage2_entries(res)
    no_config = res.get("no_config") is not None
    for seed in SEEDS:
        u1 = e1.get(seed)
        why1 = "SB13 未运行（SB12 %s）" % sb12_word(res) if no_config else _why(u1, "SB13 %s%d" % (S1_PREFIX, seed))
        out[("stage1", seed)] = {"name": "%s%d" % (S1_PREFIX, seed), "source": "SB13", "entry": u1,
                                 "values": AN6.model_values(u1, nref) if u1 and nref else None, "why": why1}
        u2 = e2.get(seed)
        why2 = "SB14 未运行（SB12 %s）" % sb12_word(res) if no_config else _why(u2, "SB14 %s%d" % (S2_PREFIX, seed))
        out[("stage2", seed)] = {"name": "%s%d" % (S2_PREFIX, seed), "source": "SB14", "entry": u2,
                                 "values": AN6.model_values(u2, nref) if u2 and nref else None, "why": why2}
    return out


def judge(res, rec13):
    ms = models(res, rec13)
    e1 = stage1_entries(rec13)
    outcomes = {}
    for seed in SEEDS:
        u = e1.get(seed) or {}
        outcomes[seed] = u.get("outcome") if "train" in (u.get("parts_done") or []) else None
    return verdict({k: m["values"] for k, m in ms.items()}, outcomes, {k: m["why"] for k, m in ms.items()},
                   sb12_word(res))


# ------------------------------------------------------------------------------------------------ side by side

def grow_rows(an):
    rows = []
    for stage, _ in AN7.STAGES:
        for seed in SEEDS:
            m = an["models"]["%s-%d" % (stage, seed)]
            label = "GROW2 %s 种子 %d（%s）" % ("阶段 1" if stage == "stage1" else "阶段 2", seed, m["source"])
            rows.append((label, m["values"], m["name"]))
    return rows


# ------------------------------------------------------------------------------------------------ rows

def stage2_row(u):
    s1 = u.get("stage1") or {}
    tf = s1.get("tables_file") or {}
    cmp = s1.get("compare") or {}
    ec = u.get("end_check") or {}
    return {"name": u.get("name"), "seed": u.get("seed"), "status": u.get("status"), "end": u.get("end"),
            "stage1_step": s1.get("step"),
            "tables_file": {k: tf.get(k) for k in ("path", "sha256_equal", "tables_sha256_equal",
                                                   "dictionary_sha256_equal", "prefix_rows_equal", "rows",
                                                   "model_rows", "hash_seconds", "load_seconds")} if tf else None,
            "stage1_equal": cmp.get("equal"), "stage1_acq": [frac(cmp.get("acq1")), frac(cmp.get("acq2"))],
            "sb13_acq": [frac(cmp.get("sb13_acq1")), frac(cmp.get("sb13_acq2"))],
            "stage1_differing_facts": cmp.get("differing_facts"),
            "a0": frac((u.get("start") or {}).get("a0")), "outcome": u.get("outcome"),
            "switch_step": u.get("switch_step"), "s_star": u.get("s_star"), "stop_step": u.get("stop_step"),
            "steps": u.get("steps_run"),
            "end_check": {k: frac(ec.get(k)) for k in ("acq1", "acq2")} if ec else None,
            "n_check": u.get("n_check"), "step_seconds": u.get("step_seconds"), "gpu_seconds": u.get("gpu_seconds"),
            "memory_peak_reserved": AN6.peak_reserved(u), "parts_done": u.get("parts_done")}


def a3_rows(res, rec13):
    """A3 after the training of the four models (sb12_analysis.a3_row; the per-layer values stay in the units)."""
    ms = models(res, rec13)
    out = []
    for stage, _ in AN7.STAGES:
        for seed in SEEDS:
            m = ms[(stage, seed)]
            out.append({"model": m["name"], "source": m["source"],
                        "a3": AN12.a3_row((m["entry"] or {}).get("stats"))})
    return out


def analyze(res, rec13):
    ms = models(res, rec13)
    v = judge(res, rec13)
    nref = res.get("n_reference")
    return {"verdict": v,
            "models": {"%s-%d" % k: {"name": m["name"], "source": m["source"], "values": m["values"],
                                     "status": (m["entry"] or {}).get("status"), "why": m["why"]}
                       for k, m in ms.items()},
            "config": (rec13 or {}).get("config"), "stage2": [stage2_row(u) for _, u in
                                                               sorted(stage2_entries(res).items())],
            "a3": a3_rows(res, rec13), "thresholds": AN7.recompute_thresholds(),
            "n": AN6.n_values(nref) if nref else None, "n_message": AN7.MESSAGE_N,
            "seconds_by_kind": AN6.seconds_by_kind(res.get("units", []))}


def intervals(res):
    out = {}
    for _, u in sorted(stage2_entries(res).items()):
        if u.get("evaluation") or u.get("d2prime") or u.get("gsm8k"):
            out[u["name"]] = AN6.model_intervals(u, res, ("SB14", u["name"]))
    return out


# ------------------------------------------------------------------------------------------------ outputs

def first_line(word):
    return '{"label": "%s", "verdict": "%s",' % (SD.SANDBOX_LABEL, word)


def result_text(res, an):
    """sb14_result.json: the first line gives the label and the verdict word, the rest is the record."""
    body = {k: v for k, v in res.items() if k not in ("label", "verdict")}
    body["analysis"] = an
    rest = json.dumps(AN6._plain(body), ensure_ascii=False, indent=1)
    text = first_line(an["verdict"]["word"]) + "\n" + rest[1:].lstrip("\n") + "\n"
    json.loads(text)
    return text


def write_outputs(res, rec13, out_dir, note, ivs=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = analyze(res, rec13)
    if ivs is not None:
        an["intervals"] = ivs
    write_atomic(out_dir / RESULT_JSON, result_text(res, an))
    write_atomic(out_dir / SUMMARY_MD, summary_md(res, rec13, an, note))
    return an


_sat, _thr = AN11._sat, AN11._thr


def summary_md(res, rec13, an, note=None):
    v = an["verdict"]
    L = ["%s · 判定：%s" % (SD.SANDBOX_LABEL, v["word"]), ""]
    if note:
        L += ["**%s**" % note, ""]
    cfg = an.get("config") or {}
    L += ["# SB14 摘要：GROW2 阶段 2 与判定", "",
          "依据：metrix/sandbox/sb14/OWNER_MESSAGE.md（D、E 部分）；判定规则写在 sb14_analysis.py（E1、E2 的门槛与 SB7、SB11 "
          "相同，复用 sb7_analysis.verdict）。只用 TRAIN 与 DEV，不生成、不读取任何 TEST。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code"))]
    if res.get("no_config") is not None:
        nc = res["no_config"]
        L += ["- SB12 没有合格配置（NO_CONFIG）：SB13、SB14 未运行（B 部分）；SB12 的结果 `%s`（sha256 `%s…`）；本文件由 "
              "`%s` 在 CPU 上写出" % (nc["path"], nc["sha256"][:16], " ".join(nc["command"]))]
    else:
        s13 = res.get("sb13") or {}
        L += ["- 配置（SB12 选中）：%s，层 %s，lr %s" % (cfg.get("name"), AN12._layers(cfg.get("layers")), cfg.get("lr")),
              "- SB13 的结果：`%s`（sha256 `%s…`，提交 %s，主机 %s，同一主机：%s）" % (
                  s13.get("path"), (s13.get("sha256") or "")[:16], s13.get("code_commit"), s13.get("host"),
                  s13.get("same_host"))]
    L += ["- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无"), "",
          "## 判定：%s" % v["word"], ""]
    if v["listed"]:
        L += ["%s：" % ("不满足的项" if v["word"] == FAIL else "缺失的项"), ""] + ["- %s" % x for x in v["listed"]] + [""]
    if v["word"] == FAIL and v["missing_listed"]:
        L += ["另有缺失的项：", ""] + ["- %s" % x for x in v["missing_listed"]] + [""]
    L += ["| 规则 | 项 | 数值 | 阈值 | 满足 |", "|---|---|---|---|---|"]
    for i in v["items"]:
        L.append("| %s | %s | %s | %s | %s |" % (i["rule"], i["item"], AN7._show(i["value"]), _thr(i["threshold"]),
                                                 _sat(i["satisfied"]) + ("" if i["missing"] is None else
                                                                         "（%s）" % i["missing"])))
    L += ["", "判定词（E 部分）：全部满足 → GROW2_PASS；任一实测项不满足或 SB12 为 NO_CONFIG → GROW2_FAIL；无不满足项但有缺失 → "
          "INVALID（只补跑缺失部分）。之后怎样做由 Review Gate 与 Owner 决定。", ""]
    n = an["n"]
    nref = res.get("n_reference") or {}
    if n:
        L += ["N 的参照（%s；精确值）：D2' %s，GSM8K %s，IFEval loose %s。" % (
            nref.get("source"), AN6.fq(n["d2prime"]), AN6.fq(n["gsm8k"]), AN6.fq(n["ifeval_loose"])), ""]
    th = an["thresholds"]
    L += ["## E2 后三项阈值的重算（只报告；判定用 SB7 的数值）", "", "来源：%s；规则：%s。" % (th["source"], th["rule"]), "",
          "| 项 | 模型 | 95% 区间 | 半宽 | 半宽 / √2 | 重算阈值 | 消息 |", "|---|---|---|---|---|---|---|"]
    for key, it in th["items"].items():
        for m, p in it["per_model"].items():
            L.append("| %s | SB4 %s | [%+.4f, %+.4f] | %.4f | %.4f | %s | %s |" % (
                key, m, p["ci_low"], p["ci_high"], p["half_width"], p["over_sqrt2"], p["threshold"], it["message"]))
    if an["stage2"]:
        L += ["", "## GROW2 阶段 2（D 部分；阶段 1 的表与字典来自 SB13 的文件）", "",
              "| 模型 | 状态 | 阶段 1 步 | 文件 sha256 / tables_sha256 / dictionary_sha256 相同 | 载入后批 1 的行与文件相同、其余行为零 | "
              "文件行数 / 阶段 2 字典行数 | 阶段 1 打分相同 | 阶段 1 Acq1 / Acq2（SB13） | a₀ | 结果 | 转细检 | s* | 训练步数 | "
              "终点 Acq1 / Acq2（检查） | 每步秒数（均值/最大） | GPU 秒 | 显存峰值 reserved |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in an["stage2"]:
            ss, ec, tf = r.get("step_seconds") or {}, r.get("end_check") or {}, r.get("tables_file")
            cells = (r["name"], r["status"], r["stage1_step"],
                     "—" if not tf else "%s / %s / %s" % (tf["sha256_equal"], tf["tables_sha256_equal"],
                                                          tf["dictionary_sha256_equal"]),
                     "—" if not tf else tf["prefix_rows_equal"],
                     "—" if not tf else "%s / %s" % (tf["rows"], tf["model_rows"]),
                     r["stage1_equal"], "%s / %s（%s / %s）" % (f4(r["stage1_acq"][0]), f4(r["stage1_acq"][1]),
                                                             f4(r["sb13_acq"][0]), f4(r["sb13_acq"][1])),
                     f4(r["a0"]), r["outcome"], r["switch_step"], r["s_star"], r["steps"],
                     "%s / %s" % (f4(ec.get("acq1")), f4(ec.get("acq2"))),
                     "%s / %s" % (f4(ss.get("mean")), f4(ss.get("max"))), "%.0f" % (r["gpu_seconds"] or 0.0),
                     "—" if r["memory_peak_reserved"] is None else "%.1f GB" % (r["memory_peak_reserved"] / 1e9))
            L.append("| " + " | ".join(str(x) for x in cells) + " |")
        for r in an["stage2"]:
            if r["status"] not in (None, "DONE"):
                L += ["", "- %s：%s" % (r["name"], r["end"])]
    L += ["", "## A3 的记录", "", "### 字典（不依赖模型）", ""]
    L += AN12.dictionary_lines(res.get("dictionary") or (rec13 or {}).get("dictionary"),
                               res.get("trigger") or (rec13 or {}).get("trigger"))
    L += ["", "### 训练后的表（四个模型）", "",
          "被更新的行：该次训练中数值改变的行；非零行：表中非零的行（阶段 2 的表含阶段 1 的行）；残差流范数：该层输入（本层注入之前）"
          "在该阶段训练句上的平均 L2；触发率：全部位置中命中字典键的比例（阶段 1 的模型用阶段 1 字典，阶段 2 的模型用阶段 2 字典）。", ""]
    L += AN13.a3_table([("%s（%s）" % (r["model"], r["source"]), r["a3"]) for r in an["a3"]])
    L += ["", "各层的行范数与残差流范数（每层一行）见 sb13_result.json 与 sb14_result.json 的 units[].stats.tables。"]
    ivs13 = ((rec13 or {}).get("analysis") or {}).get("intervals") or {}
    ivs14 = an.get("intervals") or {}
    rows = [(label, vals, (ivs13 if name.startswith(S1_PREFIX) else ivs14).get(name))
            for label, vals, name in grow_rows(an)]
    rag, rag_rec = AN11.rag_row()
    side = rows + AN11.diet_rows() + AN7.sb4_rows() + AN7.e2b_rows() + [rag]
    L += ["", "## 四个模型的全部尺子，与 SB7 DIET、SB4 F/A/R-T、E2B F-rep4、RAG 并排（相对 N；区间为与 N 之差的 95% 区间）", "",
          "N 的参照：%s。SB4 的模型只有阶段 1 式的训练（批 1）；E2B F-rep4 只有 Acq 与 D1；RAG 只有 Acq（%s；sha256 `%s…`）："
          "RAG 的 D1、D2 损伤按 E2B 协议的定义为 0，不测量，表中记为「—」；RAG 未测 D2'、GSM8K、IFEval。" % (
              nref.get("source"), rag_rec["source"], rag_rec["sha256"][:16])]
    if res.get("smoke"):
        L += ["", "（冒烟：GROW2 行为冒烟模型的数值；其余行为仓库中的真实记录，只为走通代码路径。）"]
    L += [""] + AN6.ruler_table([(name, vals) for name, vals, _ in side], nref,
                                {name: iv for name, _, iv in side if iv}) if nref else ["（N 的参照缺失）"]
    L += ["", "## 各类操作的 GPU 秒数", "", ", ".join("%s %.1f" % kv for kv in sorted(an["seconds_by_kind"].items()))
          or "无"]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------ the NO_CONFIG wrap-up

def no_config(sb12_path, out_dir, command):
    """Part B / E3: SB12 selected no configuration. SB12's result (read only) must say NO_CONFIG; the SB14 result and
    summary are written with GROW2_FAIL (SB13 and SB14 not run). Returns the analysis."""
    path = Path(sb12_path).resolve()
    raw = path.read_bytes()
    rec12 = json.loads(raw.decode("utf-8"))
    if rec12.get("label") != SD.SANDBOX_LABEL or "for_sb13" not in rec12:
        raise SystemExit("REFUSED: %s is not SB12's result" % path)
    sel = rec12["for_sb13"]["selection"]
    if sel.get("word") != AN12.NO_CONFIG:
        raise SystemExit("REFUSED: SB12's selection is %s, not NO_CONFIG (this command is only for NO_CONFIG)" %
                         sel.get("word"))
    out_dir = Path(out_dir).resolve()
    if out_dir == RESULTS_DIR.resolve():
        if rec12.get("smoke"):
            raise SystemExit("REFUSED: %s is a smoke output; results/ takes the A100 result only" % path)
        ok, ref = AN11._committed_as_is(str(path.relative_to(REPO)))
        if not ok:
            raise SystemExit("REFUSED: %s is not committed as it is in %s (commit and push SB12's results first)" % (
                path, ref))
        if any((out_dir / n).exists() for n in (RESULT_JSON, SUMMARY_MD)):
            raise SystemExit("REFUSED: %s already holds SB14 results" % out_dir)
    sha = hashlib.sha256(raw).hexdigest()
    res = {"smoke": rec12.get("smoke"), "purpose": "SB14 (OWNER_MESSAGE.md B, E3): SB12 selected no configuration; "
                                                   "SB13 and SB14 are not run; the verdict",
           "started_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "host": None, "device": None,
           "code_commit": subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True,
                                         text=True).stdout.strip(),
           "gpu_seconds": 0.0, "end_reason": "SB12 NO_CONFIG: SB13 and SB14 not run", "exit_code": 0,
           "no_config": {"path": AN6.rel(path), "sha256": sha, "command": command,
                         "sb12_code_commit": rec12.get("code_commit"), "sb12_device": rec12.get("device")},
           "sb12": {"path": AN6.rel(path), "sha256": sha, "selection": sel},
           "dictionary": rec12.get("dictionary"), "trigger": rec12.get("trigger"),
           "n_reference": rec12.get("n_reference"), "units": [], "test_guard_refused": list(SD._GUARD["refused"])}
    return write_outputs(res, None, out_dir, rec12.get("smoke"))


# ------------------------------------------------------------------------------------------------------ command

def read_recorded(res):
    """The SB13 result (or, NO_CONFIG, SB12's) this record was made from; its sha256 must equal the recorded one."""
    src = res.get("sb13") if res.get("no_config") is None else res["no_config"]
    path = Path(src["path"]) if Path(src["path"]).is_absolute() else REPO / src["path"]
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != src["sha256"]:
        raise SystemExit("REFUSED: %s differs from the result SB14 read (sha256)" % path)
    return None if res.get("no_config") is not None else json.loads(raw.decode("utf-8"))


def main(argv=None):
    SD.install_test_guard()
    print(SD.SANDBOX_LABEL)
    ap = argparse.ArgumentParser(prog="sb14_analysis.py")
    ap.add_argument("result", nargs="?", help="an SB14 result to recompute")
    ap.add_argument("--no-config", metavar="SB12_RESULT", help="SB12's result with NO_CONFIG: write SB14's GROW2_FAIL")
    ap.add_argument("--out", help="with --no-config: the output directory (default metrix/sandbox/sb14/results)")
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if a.no_config:
        out = Path(a.out) if a.out else RESULTS_DIR
        an = no_config(a.no_config, out, ["python", "metrix/sandbox/sb14/sb14_analysis.py", "--no-config",
                                          a.no_config] + (["--out", a.out] if a.out else []))
        print("written %s and %s" % (out / RESULT_JSON, out / SUMMARY_MD))
        print("verdict: %s (%s)" % (an["verdict"]["word"], "; ".join(an["verdict"]["listed"])))
        return 0
    text = Path(a.result).read_text(encoding="utf-8")
    res = json.loads(text)
    stored = res.pop("analysis")
    rec13 = read_recorded(res)
    got = analyze(res, rec13)
    if "intervals" in stored:
        got["intervals"] = intervals(res)
    same = AN6._plain(got) == AN6._plain(stored)
    line1 = text.split("\n", 1)[0] == first_line(stored["verdict"]["word"])
    print("first line: %s" % text.split("\n", 1)[0])
    print("verdict recomputed: %s (stored: %s)" % (got["verdict"]["word"], stored["verdict"]["word"]))
    print("analysis recomputed from %s: %s" % (a.result, "equal to the stored one" if same else "DIFFERENT"))
    ok = same and line1
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
