"""SANDBOX：不是证据

The verdict and the summary of SKEL-2 (metrix/skeleton/OWNER_MESSAGE_2.md part B3; the difference is the bit-pattern
one of OWNER_MESSAGE_2_RULING.md). The rule is written here and nowhere else.

Per seed (101, 202) four items, each True (holds), False (does not hold) or None (not done):
  replay_equal                 the replay of DIRECT to SB16's stop steps gives SB16's end-point scoring: Acq1, Acq2
                               and the Score of every scored fact of both batches;
  detached_equals_n            after the difference is taken off, train.state_sha256 of the model is N's (every time
                               it is taken off in the unit: after the save, and when the session is closed);
  reattached_equals_trained    the difference read back from its file (mode=module; N's hash checked by the loader)
                               and hung on: train.state_sha256 is the trained model's, and the file read is the file
                               saved (sha256);
  attached_eval_equals_sb16    E2B's full DEV evaluation with the difference hung on: Acq1, Acq2 and every fact's
                               Score equal SB16's full DEV evaluation of DIRECT-<seed>.
The word:
  DELTA_FAIL   at least one item of a seed is False (the items listed; items not done are listed as missing beside
               them). A seed whose replay differs stops there (REPLAY_MISMATCH): its later items are not done, and
               the verdict is DELTA_FAIL, not INVALID -- a measured failure decides;
  INVALID      no item is False and at least one is None (not done: a unit CUT, NOT_RUN, ERROR or absent);
  DELTA_OK     all eight items are True.
The MODES unit (mode=base, mode=rag against E2B's records) is reported, not part of the word (as SKEL-1).

The four rulers of the trained model are not measured again (B1): the summary quotes SB16's values of DIRECT-<seed>
(the same model once the state_sha256 checks hold) from SB16's result.

  python metrix/skeleton/skel2_analysis.py metrix/skeleton/results/2/skel2_result.json     recompute and compare
"""
import json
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
import skel_analysis as AN1                 # noqa: E402  (the file helpers and SKEL-1's MODES row)

SD = SDD.SD
RESULT_JSON, SUMMARY_MD = "skel2_result.json", "skel2_summary.md"
SEEDS = (101, 202)
DONE = "DONE"
F = Fraction
OK, FAIL, INVALID = "DELTA_OK", "DELTA_FAIL", "INVALID"
WORDS = (OK, FAIL, INVALID)
CHECKS = (("replay_equal", "重放到 SB16 的停止步后，两批逐事实得分与 SB16 相同"),
          ("detached_equals_n", "摘下后 state_sha256 等于 N"),
          ("reattached_equals_trained", "重新加载差量并挂上后 state_sha256 等于训练后"),
          ("attached_eval_equals_sb16", "挂上状态下的完整 DEV 评测（Acq1、Acq2、逐事实得分）等于 SB16"))
CHECK_KEYS = tuple(k for k, _ in CHECKS)
RULERS = (("acq1", "Acq1"), ("acq2", "Acq2"), ("d1_diff", "D1-diff（ΔNLL）"), ("d2prime_drop", "D2' 下降"),
          ("gsm8k_drop", "GSM8K 下降"), ("ifeval_loose_drop", "IFEval loose 下降"))


def verdict(per_seed, why=None):
    """The word (module docstring). `per_seed`: {seed: {check key: True / False / None}} (a seed without an entry:
    every item None); `why`: {seed: why its items are missing}. Returns {"word", "items" (every item with its
    reading), "failed", "missing", "listed" (the texts the summary lists)}."""
    why = why or {}
    items, failed, missing = [], [], []
    for s in SEEDS:
        got = per_seed.get(s) or {}
        for key, text in CHECKS:
            v = got.get(key)
            if v is not True and v is not False:
                v = None
            item = {"seed": s, "key": key, "name": "种子 %d：%s" % (s, text), "holds": v,
                    "reading": {True: "成立", False: "不成立", None: "没做完"}[v]}
            if v is None:
                item["why"] = why.get(s) or "没有做到这一项"
                missing.append(item)
            elif v is False:
                failed.append(item)
            items.append(item)
    word = FAIL if failed else (INVALID if missing else OK)
    listed = ["%s：不成立" % i["name"] for i in failed] + ["%s：没做完（%s）" % (i["name"], i["why"]) for i in missing]
    return {"word": word, "items": items, "failed": [i["name"] for i in failed],
            "missing": [i["name"] for i in missing], "listed": listed}


def delta_entries(res):
    return {int(u["name"].rsplit("-", 1)[1]): u for u in res.get("units", [])
            if str(u.get("name", "")).startswith("DELTA-")}


def judge(res):
    units = delta_entries(res)
    per_seed, why = {}, {}
    for s in SEEDS:
        u = units.get(s)
        per_seed[s] = dict((u or {}).get("checks") or {})
        if u is None or u.get("status") != DONE:
            why[s] = "DELTA-%d：%s（%s）" % (s, (u or {}).get("status") or "没有这个单元", (u or {}).get("end"))
    return verdict(per_seed, why)


def seed_row(u):
    h, f, c = u.get("hashes") or {}, u.get("delta_file") or {}, u.get("compare") or {}
    e = u.get("eval_compare") or {}
    return {"name": u["name"], "seed": u.get("seed"), "status": u.get("status"), "end": u.get("end"),
            "checks": u.get("checks"), "steps": [s.get("steps_run") for s in u.get("stages") or []],
            "sb16_stops": [(u.get("sb16") or {}).get(k) for k in ("stop1", "stop2")],
            "replay": {k: c.get(k) for k in ("acq1", "acq2", "sb16_acq1", "sb16_acq2", "facts", "equal")},
            "replay_differing": len(c.get("differing_facts") or []) if c else None,
            "hashes": h, "file": {k: f.get(k) for k in ("path", "bytes", "sha256", "module_state_sha256", "values",
                                                         "changed_values", "tensors", "aliases")},
            "eval": {k: e.get(k) for k in ("acq1", "acq2", "sb16_acq1", "sb16_acq2", "facts", "equal",
                                           "all_units_equal")},
            "eval_differing": len(e.get("differing_facts") or []) if e else None,
            "gpu_seconds": u.get("gpu_seconds")}


def sb16_rulers(rec16):
    """SB16's values of DIRECT-<seed> (quoted, not measured again): {seed: {ruler: value}}."""
    out = {}
    for s, u in sorted(AN16.seed_entries(rec16).items()):
        vals = AN6.model_values(u, rec16["n_reference"])
        out[s] = {k: vals.get(k) for k, _ in RULERS}
    return out


def analyze(res, rec16):
    return {"verdict": judge(res),
            "seeds": [seed_row(u) for _, u in sorted(delta_entries(res).items())],
            "sb16_rulers": sb16_rulers(rec16),
            "modes": AN1.modes_row(res),
            "seconds_by_kind": AN6.seconds_by_kind(res.get("units", []))}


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


def write_outputs(res, rec16, out_dir, note):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = analyze(res, rec16)
    AN1.write_atomic(out_dir / RESULT_JSON, result_text(res, an))
    AN1.write_atomic(out_dir / SUMMARY_MD, summary_md(res, an, note))
    return an


def _yes(x):
    return {True: "成立", False: "**不成立**", None: "没做完"}[x if x in (True, False) else None]


def _same(x):
    return {True: "相同", False: "**不同**", None: "—"}[x if x in (True, False) else None]


def _sha(x):
    return "`%s`" % x if x else "—"


def _val(key, v):
    if v is None:
        return "—"
    return AN6.sgn(v) if key == "d1_diff" else AN6.fq(v)


def summary_md(res, an, note=None):
    v = an["verdict"]
    s16, d = res.get("sb16") or {}, res.get("delta") or {}
    L = ["%s · 判定：%s" % (SD.SANDBOX_LABEL, v["word"]), ""]
    if note:
        L += ["**%s**" % note, ""]
    L += ["# SKEL-2 摘要：把 DIRECT（全参数）训练出的权重与 N 的差做成可挂上、摘下的文件（位模式差量）", "",
          "依据：metrix/skeleton/OWNER_MESSAGE_2.md（A、B 部分）与 metrix/skeleton/OWNER_MESSAGE_2_RULING.md（差量的定义"
          "改为 int32 位模式之差）；判定规则写死在 skel2_analysis.py。只用 TRAIN 与 DEV，不生成、不读取任何 TEST。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code")),
          "- 差量：%s；文件类型字段 `%s`；挂上 = 每个参数张量的位模式原地加（int32 环绕），摘下 = 原地减；不保存 N 的副本"
          % (d.get("form"), d.get("kind")),
          "- 训练：SB16 的 DIRECT 重放（sb16_train.train_f；E2B 的 F-stage1 与 F-rep4.stage2，按 SB16 记录的停止步，"
          "不做检查）",
          "- SB16 的结果：`%s`（sha256 `%s…`，提交 %s，主机 %s，设备 %s；与本次设备全名相同：%s）" % (
              s16.get("path"), (s16.get("sha256") or "")[:16], s16.get("code_commit"), s16.get("host"),
              (s16.get("device") or {}).get("name"), s16.get("same_device")),
          "- N 的 state_sha256（E2B 的记录）：%s" % _sha((res.get("n") or {}).get("state_sha256")),
          "- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无"), "",
          "## 判定：%s" % v["word"], ""]
    if v["word"] == OK:
        L += ["两个种子的四项全部成立。", ""]
    else:
        L += ["不成立或没做完的项：", ""] + ["- %s" % x for x in v["listed"]] + [""]
    L += ["## 判定表（B3；每个种子四项）", "", "| 种子 | 项 | 判读 |", "|---|---|---|"]
    for i in v["items"]:
        L.append("| %d | %s | %s |" % (i["seed"], i["name"].split("：", 1)[1], _yes(i["holds"])))
    L += ["", "规则：两个种子的四项都成立为 DELTA_OK；任一项不成立为 DELTA_FAIL（列出项；重放不同的种子就此停止，"
          "它后面没做的项列为没做完）；没有不成立的项而有没做完的项为 INVALID。MODES 单元只报告，不进入判定。", "",
          "## 重放与评测的核对", "",
          "| 单元 | 状态 | 步数（阶段 1 + 2）/ SB16 的停止步 | 重放后两批打分 Acq1 / Acq2（SB16 的） | 逐事实得分 | 挂上后完整 DEV "
          "评测 Acq1 / Acq2（SB16 的） | 逐事实得分 | 评测的全部单元（QA、D1、D2）与 SB16 |", "|---|---|---|---|---|---|---|---|"]
    for r in an["seeds"]:
        rp, ev = r["replay"], r["eval"]
        L.append("| %s | %s | %s / %s | %s / %s（%s / %s） | %s | %s / %s（%s / %s） | %s | %s |" % (
            r["name"], r["status"], " + ".join(str(x) for x in r["steps"]) or "—",
            " + ".join(str(x) for x in r["sb16_stops"]), rp.get("acq1") or "—", rp.get("acq2") or "—",
            rp.get("sb16_acq1") or "—", rp.get("sb16_acq2") or "—",
            "—" if rp.get("equal") is None else "%s（%s 个事实，%s 个不同）" % (
                _same(rp["equal"]), rp.get("facts"), r["replay_differing"]),
            ev.get("acq1") or "—", ev.get("acq2") or "—", ev.get("sb16_acq1") or "—", ev.get("sb16_acq2") or "—",
            "—" if ev.get("equal") is None else "%s（%s 个事实，%s 个不同）" % (
                _same(ev["equal"]), ev.get("facts"), r["eval_differing"]),
            _same(ev.get("all_units_equal"))))
    for r in an["seeds"]:
        if r["status"] != DONE:
            L.append("")
            L.append("- %s：%s（%s）" % (r["name"], r["status"], r["end"]))
    L += ["", "## state_sha256（train.state_sha256；逐位）", "",
          "| 单元 | 训练后 | 训练后 = SB16 重放的记录 | 求差用的 N = N 的记录 | 摘下后 = N | 重新加载并挂上后 = 训练后 | 关闭（再次摘下）后 = N |",
          "|---|---|---|---|---|---|---|"]
    for r in an["seeds"]:
        h = r["hashes"]
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["name"], _sha(h.get("trained")), _same(h.get("trained_equals_sb16")), _same(h.get("n_equal")),
            _same(h.get("detached_equal")), _same(h.get("reattached_equal")), _same(h.get("closed_equal"))))
    L += ["", "「训练后 = SB16 重放的记录」与上表「评测的全部单元与 SB16」只报告，不进入判定（SB16 记录的是它自己重放后的 "
          "state_sha256；判定只比 Acq1、Acq2 与逐事实得分）。"]
    if res.get("smoke"):
        L += ["", "CPU 冒烟说明：这两列在冒烟里可以不同——SB16 入库的冒烟记录是另一次 CPU 运行的，浮点末位（NLL、logit）与本机"
              "不同（推算：两份记录的得分全同、只在小数末位有差；没有另做实验确认原因）。"]
    L += ["",
          "## 差量文件（仓库之外；A3）", "",
          "| 单元 | 文件 | 字节 | 文件 sha256 | 差量张量 state_sha256 | 张量数 / 值的个数 | 位模式有变化的值 |",
          "|---|---|---|---|---|---|---|"]
    for r in an["seeds"]:
        f = r["file"]
        L.append("| %s | %s | %s | %s | %s | %s / %s | %s |" % (
            r["name"], "`%s`" % f["path"] if f.get("path") else "—", f.get("bytes") or "—", _sha(f.get("sha256")),
            _sha(f.get("module_state_sha256")), f.get("tensors") or "—", f.get("values") or "—",
            f.get("changed_values") if f.get("changed_values") is not None else "—"))
    L += ["", "文件里是位模式之差，不是可读的数值差；需要数值差时从 N 与挂上后的权重现算（skel_delta.numeric_difference）。",
          "", "## 四把尺子（不重测：引用 SB16 对同一模型的数值）", "",
          "来源：`%s` 的 DIRECT-101、DIRECT-202（相对 SB4 的 N）。本次运行以 state_sha256 与 DEV 评测核对挂上后的模型就是"
          "那个模型；D2'、GSM8K、IFEval 没有重测。" % s16.get("path"), "",
          "| 模型 | " + " | ".join(n for _, n in RULERS) + " |", "|---|" + "---|" * len(RULERS)]
    for s, vals in sorted(an["sb16_rulers"].items(), key=lambda kv: int(kv[0])):
        L.append("| DIRECT-%s（SB16） | %s |" % (s, " | ".join(_val(k, vals.get(k)) for k, _ in RULERS)))
    mo = an["modes"]
    L += ["", "## 三种模式的入口（A4；MODES 单元：mode=base 与 mode=rag 的 DEV-QA，与 E2B 的 N、RAG DEV 记录核对；只报告）", ""]
    if not mo or not mo.get("modes"):
        L += ["MODES 单元：%s（%s）" % ((mo or {}).get("status") or "没有运行", (mo or {}).get("end"))]
    else:
        L += ["| 模式 | Acq1 | Acq2 | 未读事实准确率 | 参照记录 | 参照的 Acq1 / Acq2 / 未读 | 三个数与逐事实得分是否相同 |",
              "|---|---|---|---|---|---|---|"]
        for name, m in mo["modes"].items():
            sm, ref = m.get("summary") or {}, m.get("reference") or {}
            L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                name, AN6.fq(sm.get("acq1")), AN6.fq(sm.get("acq2")), AN6.fq(sm.get("acc_unread")),
                ref.get("source") or "无", " / ".join(str(ref.get(k)) for k in ("acq1", "acq2", "acc_unread"))
                if ref else "—", "—" if m.get("equal") is None else ("相同" if m["equal"] else "不同（%s 个事实）" %
                                                                    len(m.get("differing_facts") or []))))
        L += ["", "mode=module 由两个 DELTA 单元走通：同一个入口读文件、按文件内的类型字段（delta_bits）分派、核对 N 的"
              "哈希、挂上、评测、关闭时摘下。LoRA 文件（skel_lora_module）仍由同一入口接受。"]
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
    rec16 = AN1.read_sb16_recorded(res)
    got = analyze(res, rec16)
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
