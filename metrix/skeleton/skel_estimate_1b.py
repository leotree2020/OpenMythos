"""SANDBOX：不是证据

GPU-time estimate of the SKEL-1b runs (metrix/skeleton/OWNER_MESSAGE_1B.md item 4; metrix/CLAUDE.md section 12
items 1, 3, 6): one seed per run (run_skel.py --config module_config_1b.json --only 101, then --only 202 followed
by MODES), each run on its own 60-minute GPU clock. Every value is marked 实测 (measured: the record it comes
from), 推算 (derived) or 假设 (an assumption).

Measured (实测; A100 80GB PCIe, the SKEL-1 runs of 2026-12-20, read only): metrix/skeleton/results/skel_result.json
(MODULE-101 DONE, MODULE-202 CUT) and metrix/skeleton/results/only202/skel_result.json (MODULE-202 DONE, MODES
DONE). The same code path as SKEL-1b's (the module hung on; only the learning rate differs), so no hook factor is
assumed any more:
- a training step: every stage's log[].step_seconds;
- a check inside a stage: every stage's checks[].check_seconds by kind (coarse = both batches, fine = the target
  batch, other = the other batch at s*);
- the operations a unit runs once (load, verify_n, save, verify_base, evaluation, d2prime) and the two DEV-QA
  evaluations of MODES: the unit's seconds;
- the operations a unit runs several times and records only as a sum (state_sha x 2, probe x 5, gen_gsm8k x 7
  batches, gen_ifeval x 5 batches): the unit's sum / the count. Their largest single time is not in the records:
  the "max" of these kinds is the largest per-unit mean (推算).
Not measured: a both-batch scoring at the end of a NEVER stage (check_end; SKEL-1 had no NEVER stage): taken as a
coarse check (the same scoring of both batches; 推算).

The schedule (the switch to per-step checks and the stop step of each stage) at 3 x F's learning rate is not known
(假设 in every case):
  SAME        each seed runs SKEL-1's own schedule of that seed (实测 at 10 x); the mean measured times;
  SLOW        OWNER_MESSAGE_1B.md item 4: SKEL-1's seed 202 (stage 1 stopped at 96, stage 2 at 174) x 1.3 for both
              seeds: stage 1 stops at 125; stage 2 would stop at 227, which is past its S_max 200, so it runs to
              200 and ends NEVER (the unit is still saved and measured). The switch steps stay SKEL-1's of seed
              202 (36 and 42; a later switch would mean fewer per-step checks). The mean measured times (the sum
              of 247 per-step checks is their number x the mean);
  SLOW_MAX    SLOW's schedule with every operation at the largest time measured for its kind (an upper bound: one
              of SKEL-1's 449 per-step checks took 13.7 s, their mean is 8.9 s).
If a run does not finish in a case, ONE_CUT reports what one single reduction would do in that case (a suggestion
only; nothing in run_skel.py is changed): the per-step checks after the switch on every 2nd step instead of every
step. That is a change of E2B's frozen stop rule (the stop can come one step late), so it would need the Owner.
The time rules replayed (sb4_estimate.simulate with skel_estimate.FIRST_ESTIMATE, as run_skel.py's Guard): no unit
starts at 55 minutes or later; no operation starts that would end after 60 minutes by 1.5 x the largest time of
its kind so far in the run (the first estimate before that).

  python metrix/skeleton/skel_estimate_1b.py
"""
import json
import math
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import skel_estimate as EST                 # noqa: E402  (puts sb17, sb16, sb6, sb4, sb3 and metrix/e2b/src on sys.path)
import sb4_estimate as EST4                 # noqa: E402

SD = EST.SD
SEEDS = EST.SEEDS
COARSE, S_MAX = EST.COARSE, EST.S_MAX
RESULTS = _HERE / "results"
SKEL1_FILES = (RESULTS / "skel_result.json", RESULTS / "only202" / "skel_result.json")
SLOW_FACTOR = 1.3                           # OWNER_MESSAGE_1B.md item 4
SLOW_SEED = 202
CASES = ("SAME", "SLOW", "SLOW_MAX")
MEAN_CASES = ("SAME", "SLOW")
COUNT = {"state_sha": 2, "probe": 5, "gen_gsm8k": 7, "gen_ifeval": 5}     # per finished MODULE unit (run_skel.py)
ONCE = ("load", "verify_n", "save", "verify_base", "evaluation", "d2prime")
REL = "metrix/skeleton/results"


def _stats(xs):
    xs = list(xs)
    return {"n": len(xs), "mean": sum(xs) / len(xs), "max": max(xs)}


def skel1_results():
    out = []
    for p in SKEL1_FILES:
        res = json.loads(p.read_text(encoding="utf-8"))
        if res.get("label") != SD.SANDBOX_LABEL or res.get("smoke") or \
                res["module_config"]["learning_rate_multiple_of_F"] != 10:
            raise SystemExit("REFUSED: %s is not an A100 result of SKEL-1" % p)
        out.append(res)
    return out


def measured(results=None):
    """({kind: {n, mean, max}}, {kind: source}, {seed: {stage: (switch step, stop step)}}) from SKEL-1's results."""
    results = results or skel1_results()
    units = [u for r in results for u in r["units"] if u["name"].startswith("MODULE-")]
    done = [u for u in units if u["status"] == "DONE"]
    stages = [st for u in units for st in u.get("stages") or []]
    m = {"step_M8": _stats(e["step_seconds"] for st in stages for e in st["log"])}
    src = {"step_M8": "stages[].log[].step_seconds of every MODULE unit"}
    for kind in ("coarse", "fine", "other"):
        m["check_%s" % kind] = _stats(c["check_seconds"] for st in stages for c in st["checks"]
                                      if c["check_kind"] == kind)
        src["check_%s" % kind] = "stages[].checks[].check_seconds of kind %s" % kind
    m["check_end"] = dict(m["check_coarse"], n=0)
    src["check_end"] = "推算: not measured (no NEVER stage in SKEL-1); a coarse check's time (both batches)"
    for k in ONCE:
        m[k] = _stats(u["seconds"][k] for r in results for u in r["units"]
                      if k in (u.get("seconds") or {}) and (u["status"] == "DONE" or k in ("load", "verify_n")))
        src[k] = "units[].seconds.%s (one operation per unit)" % k
    for k, n in COUNT.items():
        m[k] = _stats(u["seconds"][k] / n for u in done)
        src[k] = "units[].seconds.%s / %d of the DONE MODULE units (max: the largest unit mean, 推算)" % (k, n)
    modes = [mo["seconds"] for r in results for u in r["units"] if u["name"] == "MODES" and u["status"] == "DONE"
             for mo in u["modes"].values()]
    m["evaluation_qa"] = _stats(modes)
    src["evaluation_qa"] = "the MODES unit's modes.<base|rag>.seconds"
    sched = {u["seed"]: {st["number"]: (st["switch_step"], st["stop_step"]) for st in u["stages"]} for u in done}
    return m, src, sched


def schedules(case, sched):
    """{seed: {stage: (switch step, stop step, reached)}} (假设; module docstring)."""
    if case == "SAME":
        return {s: {n: sched[s][n] + (True,) for n in (1, 2)} for s in SEEDS}
    row = {}
    for n in (1, 2):
        sw, stop = sched[SLOW_SEED][n]
        want = math.ceil(SLOW_FACTOR * stop)
        row[n] = (sw, min(want, S_MAX[n]), want <= S_MAX[n])
    return {s: dict(row) for s in SEEDS}


def thin_fine(ops, every):
    """ONE_CUT (module docstring): of a stage's per-step checks only every `every`-th stays (and the last one)."""
    idx = [i for i, o in enumerate(ops) if o[0] == "check_fine"]
    drop = {i for n, i in enumerate(idx, 1) if n % every and i != idx[-1]}
    return [o for i, o in enumerate(ops) if i not in drop]


def run_ops(case, m, sched, fine_every=1):
    """{seed: ({unit: [(kind, seconds)]}, the unit order)} of the two single-seed runs, in run_skel.py's order."""
    pick = "mean" if case in MEAN_CASES else "max"
    sec = {k: (v[pick], "") for k, v in m.items()}
    plan = schedules(case, sched)
    out = {}
    for i, seed in enumerate(SEEDS):
        name = "MODULE-%d" % seed
        o = [("load",) + sec["load"], ("verify_n",) + sec["verify_n"]]
        o += [("probe",) + sec["probe"]] * 2 + [("state_sha",) + sec["state_sha"]]
        for n in (1, 2):
            o += thin_fine(EST.stage_ops(sec, *plan[seed][n]), fine_every)
        o += [("state_sha",) + sec["state_sha"], ("probe",) + sec["probe"], ("save",) + sec["save"],
              ("probe",) + sec["probe"], ("verify_base",) + sec["verify_base"], ("probe",) + sec["probe"]]
        o += EST.measure_ops(sec)
        ops = {name: o, "MODES": [("load",) + sec["load"]] + [("evaluation_qa",) + sec["evaluation_qa"]] * 2}
        out[seed] = (ops, (name,) + (("MODES",) if i > 0 else ()))
    return out


def simulate(ops, order):
    return EST4.simulate(ops, first=EST.FIRST_ESTIMATE, order=order)


def answers(m, sched, fine_every=1):
    """{case: {seed: (rows, clock, unlimited seconds)}}."""
    out = {}
    for case in CASES:
        out[case] = {}
        for seed, (ops, order) in run_ops(case, m, sched, fine_every).items():
            rows, clock = simulate(ops, order)
            out[case][seed] = (rows, clock, sum(s for name in order for _, s, *_ in ops[name]))
    return out


def all_done(ans):
    return {case: {seed: all(r["status"] == "DONE" for r in rows) for seed, (rows, _, _) in per.items()}
            for case, per in ans.items()}


def report():
    m, src, sched = measured()
    ans = answers(m, sched)
    L = [SD.SANDBOX_LABEL, "", "# SKEL-1b 的时间估算（OWNER_MESSAGE_1B.md 第 4 项；metrix/CLAUDE.md 第 12 节）", "",
         "运行环境：只读仓库里已有的 A100 记录做算术，不加载模型。每个数标明 实测 / 推算 / 假设。运行方式：一次一个种子"
         "（`--only 101`；`--only 202` 之后接 MODES），各自 60 分钟的 GPU 时钟。", "",
         "## 实测值（SKEL-1 在 A100 80GB PCIe 上的两次运行：`%s/skel_result.json`、`%s/only202/skel_result.json`）" % (
             REL, REL), "", "| 操作 | 均值（秒） | 最大（秒） | 次数 | 出处 |", "|---|---|---|---|---|"]
    for k in ("step_M8", "check_coarse", "check_fine", "check_other", "check_end", "load", "verify_n", "state_sha",
              "probe", "save", "verify_base", "evaluation", "d2prime", "gen_gsm8k", "gen_ifeval", "evaluation_qa"):
        L.append("| %s | %.3f | %.3f | %d | %s |" % (k, m[k]["mean"], m[k]["max"], m[k]["n"], src[k]))
    L += ["", "SKEL-1（学习率 10 × F）实测进度：" + "；".join(
        "种子 %d 阶段 1 第 %d 步转逐步检查、第 %d 步停，阶段 2 第 %d 步转、第 %d 步停" % (
            s, sched[s][1][0], sched[s][1][1], sched[s][2][0], sched[s][2][1]) for s in SEEDS) +
          "。时间的大头是逐步检查（check_fine）：每次约 %.1f 秒，一步训练只有约 %.2f 秒。" % (
              m["check_fine"]["mean"], m["step_M8"]["mean"]), "",
          "## 各情形（学习率 3 × F 时的进度是假设：没有这个学习率的运行记录）", ""]
    for case in CASES:
        plan = schedules(case, sched)
        L += ["### %s" % case, "",
              "进度（假设）：" + "；".join("种子 %d：%s" % (s, "，".join(
                  "阶段 %d 第 %d 步转逐步检查、第 %d 步%s" % (n, plan[s][n][0], plan[s][n][1],
                                                 "停（REACHED）" if plan[s][n][2] else "到上限（NEVER）")
                  for n in (1, 2))) for s in SEEDS) + "。操作耗时取实测的%s。" % (
                      "均值" if case in MEAN_CASES else "最大值（上界）"), "",
              "| 运行 | 单元 | 操作数 | 合计（秒） | 其中：训练步 | 训练中的检查 | sha256 / 探针 / 存取 | 四把尺子 | 按时间规则重放 | "
              "结束时的钟（秒） |", "|---|---|---|---|---|---|---|---|---|---|"]
        for seed, (ops, order) in run_ops(case, m, sched).items():
            rows = ans[case][seed][0]
            for r in rows:
                by = EST.totals(ops[r["model"]])
                g = lambda *ks: sum(by.get(k, 0.0) for k in ks)        # noqa: E731
                L.append("| --only %d | %s | %d | %.0f | %.0f | %.0f | %.0f | %.0f | %s%s | %.0f |" % (
                    seed, r["model"], len(ops[r["model"]]), sum(by.values()), g("step_M8"),
                    g("check_coarse", "check_fine", "check_other", "check_end"),
                    g("load", "verify_n", "state_sha", "probe", "save", "verify_base"),
                    g("evaluation", "evaluation_qa", "d2prime", "gen_gsm8k", "gen_ifeval"), r["status"],
                    "" if not r["stop"] else "（%s）" % r["stop"], r["end_clock"]))
        L += ["", "不受时间规则限制时的总和：" + "；".join("种子 %d 的运行 %.0f 秒（%.1f 分钟）" % (
            s, ans[case][s][2], ans[case][s][2] / 60) for s in SEEDS) + "。", ""]
    L += ["## 每个种子能否在自己的 60 分钟内做完", ""]
    done = all_done(ans)
    for case in CASES:
        L.append("- %s：%s。" % (case, "；".join("种子 %d 的运行%s（%s；钟停在 %.0f 秒 = %.1f 分钟）" % (
            s, "做完" if done[case][s] else "**做不完**", "，".join("%s %s" % (r["model"], r["status"])
                                                             for r in ans[case][s][0]),
            ans[case][s][1], ans[case][s][1] / 60) for s in SEEDS)))
    short = [(case, s) for case in CASES for s in SEEDS if not done[case][s]]
    L += ["", "## 做不完的情形与只减一项的建议（只是建议；脚本没有改动）", ""]
    if not short:
        L.append("三种情形下两个种子都做完，没有建议。")
    else:
        cut = all_done(answers(m, sched, fine_every=2))
        cut_ans = answers(m, sched, fine_every=2)
        L += ["做不完的：%s。这些情形里 MODULE 单元在阶段 2 的逐步检查中被时间规则截断（CUT），该种子没有四把尺子的数值，合并后"
              "的判定为 INVALID。" % "、".join("%s 的种子 %d" % cs for cs in short), "",
              "时间的大头是逐步检查，所以只减一项时能起作用的只有它：把转为逐步检查之后的检查由每步一次改为每 2 步一次"
              "（其余不变）。按同样的时间规则重放："]
        for case, s in short:
            rows, clock, _ = cut_ans[case][s]
            L.append("- %s 的种子 %d：%s（%s；钟停在 %.0f 秒 = %.1f 分钟）。" % (
                case, s, "做完" if cut[case][s] else "**仍做不完**",
                "，".join("%s %s" % (r["model"], r["status"]) for r in rows), clock, clock / 60))
        L += ["", "代价：这改动的是 E2B 冻结的停止规则（停止步可能晚 1 步），模块与 DIRECT、与 SKEL-1 的停止点不再按同一规则"
              "取得；须 Owner 决定。减 GSM8K 或 IFEval 的题数不够：四把尺子一共约 %.0f 秒，而 SLOW_MAX 超出约 %.0f 秒。"
              "本次准备没有做任何这样的改动。" % (
                  sum(m[k]["max"] * n for k, n in (("evaluation", 1), ("d2prime", 1), ("gen_gsm8k", 7),
                                                   ("gen_ifeval", 5))),
                  max(ans[c][s][2] for c, s in short) - 3600)]
    L += ["", "依据：各操作的耗时为 SKEL-1 的 A100 实测（同一条代码路径，模块挂着；重复多次的操作只有单元内的合计，单次最大值"
          "为推算）；check_end 为推算；学习率 3 × F 时的转换步与停止步为假设（SAME：与 10 × 时相同；SLOW、SLOW_MAX：消息第 4 项"
          "的 × 1.3）。"]
    return "\n".join(L) + "\n"


def main():
    SD.install_test_guard()
    sys.stdout.write(report())
    return 0


if __name__ == "__main__":
    sys.exit(main())
