"""SANDBOX：不是证据

SB16 analysis (metrix/sandbox/sb16/OWNER_MESSAGE.md part B; SB17's analysis imports this module), from the entries
run_sb16.py writes:

- per DIRECT seed (101, 202): status, E2B's stop steps, the steps and sentences trained, the replay's scoring of
  both batches against E2B's end-point check (equal or the differing facts), the state_sha256 comparison (report
  only), step seconds, GPU seconds, the memory peak;
- its rulers (sb6_analysis.model_values) relative to N: Acq1, Acq2, D1-diff (delta NLL against N's DEV units), D2'
  (method 4 plain; drop = N's accuracy - the model's), GSM8K (drop), IFEval strict and loose (drop);
- intervals (after the GPU clock stopped, CPU only; sb6_analysis.model_intervals: 95% percentile intervals, E2B's
  bootstrap seed and functions, as SB4 / SB6); purposes 'SB16:<what>:<model>-N';
- for_sb17: what SB17's checks and verdict read (B3): the device, the rulers' identity, per seed its status, stop
  steps, comparison and whether it is missing for the verdict (REPLAY_MISMATCH, or not measured to the end).
The verdict (part D) is SB17's (sb17_analysis.py); nothing here judges.

  python metrix/sandbox/sb16/sb16_analysis.py metrix/sandbox/sb16/results/sb16_result.json
      recomputes the analysis and the intervals from the JSON and compares them with the stored ones (PASS if equal)
"""
import json
import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
for _p in (_HERE, _HERE.parent / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                      # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb6_analysis as AN6                  # noqa: E402

SD = SDD.SD
RESULT_JSON, SUMMARY_MD = "sb16_result.json", "sb16_summary.md"
DONE, REPLAY_MISMATCH = "DONE", "REPLAY_MISMATCH"
SEEDS = (101, 202)
frac, f4, rel = AN6.frac, AN6.f4, AN6.rel


def seed_entries(res):
    return {int(u["name"].rsplit("-", 1)[1]): u for u in res.get("units", [])
            if str(u.get("name", "")).startswith("DIRECT-")}


def trained(u):
    """{"steps", "sentences", "batch1", "batch2"} over the unit's stages (the steps actually run)."""
    out = {"steps": 0, "sentences": 0, "batch1": 0, "batch2": 0}
    for st in u.get("stages") or []:
        s = st.get("sentences")
        if s:
            for k in out:
                out[k] += s[k]
    return out


def seed_row(u, nref):
    cmp, sha = u.get("compare") or {}, u.get("state_sha256") or {}
    e2b = u.get("e2b") or {}
    return {"name": u.get("name"), "seed": u.get("seed"), "status": u.get("status"), "end": u.get("end"),
            "e2b_stop": [e2b.get("stop1"), e2b.get("stop2")], "trained": trained(u),
            "stage_steps": [st.get("steps_run") for st in u.get("stages") or []],
            "equal": cmp.get("equal"), "acq": [frac(cmp.get("acq1")), frac(cmp.get("acq2"))],
            "e2b_acq": [frac(cmp.get("e2b_acq1")), frac(cmp.get("e2b_acq2"))],
            "differing_facts": cmp.get("differing_facts"), "state_sha256_equal": sha.get("equal"),
            "values": AN6.model_values(u, nref) if u.get("status") is not None else None,
            "step_seconds": [st.get("step_seconds") for st in u.get("stages") or []],
            "gpu_seconds": u.get("gpu_seconds"), "memory_peak_reserved": AN6.peak_reserved(u),
            "parts_done": u.get("parts_done")}


def analyze(res):
    nref = res.get("n_reference")
    rows = [seed_row(u, nref) for _, u in sorted(seed_entries(res).items())] if nref else []
    return {"seeds": rows, "seconds_by_kind": AN6.seconds_by_kind(res.get("units", [])),
            "n": AN6.n_values(nref) if nref else None}


def intervals(res):
    out = {}
    for _, u in sorted(seed_entries(res).items()):
        if u.get("evaluation") or u.get("d2prime") or u.get("gsm8k"):
            out[u["name"]] = AN6.model_intervals(u, res, ("SB16", u["name"]))
    return out


def for_sb17(res):
    """B3: what SB17 reads beside the units themselves."""
    seeds = {}
    for seed, u in sorted(seed_entries(res).items()):
        cmp = u.get("compare") or {}
        status = u.get("status")
        seeds[str(seed)] = {
            "name": u.get("name"), "status": status, "end": u.get("end"),
            "stop1": (u.get("e2b") or {}).get("stop1"), "stop2": (u.get("e2b") or {}).get("stop2"),
            "trained_to_stop": "train" in (u.get("parts_done") or []), "replay_equal": cmp.get("equal"),
            "differing_facts": cmp.get("differing_facts"), "trained": trained(u),
            "missing": status != DONE,
            "why": None if status == DONE else "SB16 %s：%s（%s）" % (u.get("name"), status, u.get("end"))}
    return {"smoke": res.get("smoke"), "code_commit": res.get("code_commit"), "device": res.get("device"),
            "host": res.get("host"), "way": res.get("direct_way"), "rulers": res.get("rulers"), "seeds": seeds}


# ------------------------------------------------------------------------------------------------ the outputs

def write_atomic(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_outputs(res, out_dir, note, ivs=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    an = analyze(res)
    if ivs is not None:
        an["intervals"] = ivs
    body = dict(label=SD.SANDBOX_LABEL, **{k: v for k, v in res.items() if k != "label"})
    body["analysis"] = an
    write_atomic(out_dir / RESULT_JSON, json.dumps(AN6._plain(body), ensure_ascii=False, indent=1) + "\n")
    write_atomic(out_dir / SUMMARY_MD, summary_md(res, an, note))
    return an


def summary_md(res, an, note=None):
    L = [SD.SANDBOX_LABEL, ""]
    if note:
        L += ["**%s**" % note, ""]
    L += ["# SB16 摘要：DIRECT（E2B 的 F-rep4 原样）的终点评测", "",
          "依据：metrix/sandbox/sb16/OWNER_MESSAGE.md（A1、B 部分）。只用 TRAIN 与 DEV（GSM8K train、IFEval），不生成、"
          "不读取任何 TEST。判定（D 部分）由 SB17 的分析脚本给出；本文件只列 SB16 的数值。", "",
          "- 运行：%s；主机 %s；设备 %s；提交 %s" % (res.get("started_utc"), res.get("host"),
                                            (res.get("device") or {}).get("name"), res.get("code_commit")),
          "- GPU 时钟：%.0f 秒；结束原因：%s；退出码 %s" % (res.get("gpu_seconds") or 0.0, res.get("end_reason"),
                                                  res.get("exit_code")),
          "- 做法（B2）：%s" % res.get("direct_way"),
          "- TEST 守卫拒绝的路径：%s" % (res.get("test_guard_refused") or "无"), "",
          "## 重放与 E2B 终点检查的核对（B1）", "",
          "| 模型 | 状态 | E2B 停止步（阶段 1 / 阶段 2） | 重放步数 | 训练句数（批 1 / 批 2） | 重放后 Acq1 / Acq2 | E2B 终点 "
          "Acq1 / Acq2 | 逐事实得分相同 | 不同的事实数 | state_sha256 相同（只报告） | 每步秒数均值（阶段 1 / 2） | GPU 秒 | "
          "显存峰值 reserved |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in an["seeds"]:
        tr = r["trained"]
        ss = ["—" if not s or not s.get("n") else "%.4f" % s["mean"] for s in r["step_seconds"]]
        cells = (r["name"], r["status"], "%s / %s" % tuple(r["e2b_stop"]),
                 " + ".join(str(x) for x in r["stage_steps"]) or "—",
                 "%d（%d / %d）" % (tr["sentences"], tr["batch1"], tr["batch2"]),
                 "%s / %s" % (f4(r["acq"][0]), f4(r["acq"][1])), "%s / %s" % (f4(r["e2b_acq"][0]), f4(r["e2b_acq"][1])),
                 {True: "是", False: "否", None: "—"}[r["equal"]],
                 "—" if r["differing_facts"] is None else len(r["differing_facts"]),
                 {True: "是", False: "否", None: "—"}[r["state_sha256_equal"]], " / ".join(ss) or "—",
                 "%.0f" % (r["gpu_seconds"] or 0.0),
                 "—" if r["memory_peak_reserved"] is None else "%.1f GB" % (r["memory_peak_reserved"] / 1e9))
        L.append("| " + " | ".join(str(x) for x in cells) + " |")
    for r in an["seeds"]:
        if r["status"] != DONE:
            L += ["", "- %s：%s" % (r["name"], r["end"])]
            if r["differing_facts"]:
                L.append("  - 不同的事实（前 20 个）：%s" % ", ".join(r["differing_facts"][:20]))
    nref = res.get("n_reference")
    if nref:
        L += ["", "## 尺子（相对 N；区间为与 N 之差的 95% 区间）", "", "N 的参照：%s。" % nref.get("source"), ""]
        L += AN6.ruler_table([(r["name"], r["values"]) for r in an["seeds"]], nref, an.get("intervals"))
    L += ["", "## 各类操作的 GPU 秒数", "", ", ".join("%s %.1f" % kv for kv in sorted(an["seconds_by_kind"].items()))]
    return "\n".join(L) + "\n"


def main(argv=None):
    SD.install_test_guard()
    argv = sys.argv[1:] if argv is None else argv
    print(SD.SANDBOX_LABEL)
    res = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    stored = res.pop("analysis")
    got = analyze(res)
    if "intervals" in stored:
        got["intervals"] = intervals(res)
    same = AN6._plain(got) == AN6._plain(stored)
    same7 = AN6._plain(for_sb17(res)) == AN6._plain(res.get("for_sb17"))
    print("analysis recomputed from %s: %s" % (argv[0], "equal to the stored one" if same else "DIFFERENT"))
    print("for_sb17 recomputed: %s" % ("equal to the stored one" if same7 else "DIFFERENT"))
    ok = same and same7
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
