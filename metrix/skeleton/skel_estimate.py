"""SANDBOX：不是证据

GPU-time and memory estimate of the SKEL-1 run (metrix/skeleton/OWNER_MESSAGE.md part B3; metrix/CLAUDE.md section
12 items 1, 3, 6): the GPU seconds of every operation of run_skel.py, each value marked 实测 (measured: the record
it comes from), 推算 (derived: the basis) or 假设 (an assumption), the sum per unit, and a replay of the time rules
(sb4_estimate.simulate: no unit starts at 55 minutes or later; no operation starts that would end after 60 minutes
by 1.5 x the largest time of its kind so far, FIRST_ESTIMATE before that) that answers whether the two seeds fit
in 60 minutes.

Measured (A100 80GB PCIe; read only; sb16_estimate.measured and E2B's DEV run records):
- the F step of 8 sentences (E2B F-stage1 and F-rep4 stage 2: log[].step_seconds). B3: "the step time by E2B's
  measured F step (an upper bound)": the module's step runs the same forward pass plus 196 low-rank products and
  the backward pass down to the first layer's A, and updates 69.7 M parameters instead of 1.72 G; whether it is
  really below F's step is 推算 (no LoRA step has been timed on this model with these hooks);
- E2B's checks inside a stage (checks[].event_seconds by kind: coarse = both batches, fine = the target batch,
  other = the other batch at s*);
- the model load, state_sha256 of N, E2B's full DEV evaluation, D2', the GSM8K / IFEval batch (SB6 / SB7 / SB4, as
  SB16's estimate); the RAG DEV-QA evaluation (E2B's rag_dev_record.json step_info.seconds).
Derived (推算): the probe (two forward passes of 8 training sentences: below one step); saving the module (279 MB:
a few seconds); the hooks' cost in the checks and the evaluation (196 extra low-rank products per forward pass:
taken as x HOOK_FACTOR on every measured scoring time of a model with the module hung on -- an assumption, 假设).
Assumed (假设) -- the module's schedule (no LoRA run of this recipe exists):
  EXPECTED  E2B's own schedule of the seed (switch and stop steps of F-stage1 / F-rep4), hooks x 1.0;
  SLOW      x 1.5 steps (direction file 4b item 3: E1-V1B's LoRA took about 1.5 x the steps): the switch x 1.5
            rounded up to a coarse step, the stop x 1.5; the largest measured times; hooks x HOOK_FACTOR;
  LATEST    the per-step checks from E2B's switch step and no stop: NEVER at S_max in stage 1 (then no stage 2, as
            E2B); the largest measured times; hooks x HOOK_FACTOR;
  WORST     reported only: stage 1 switches at step 6 and stops at step 160 (REACHED at the last step), stage 2
            checks every step from step 1 to step 200 (the most checks possible).
Memory (实测 peaks of SB6 / SB7 against the rule line 0.80 x the device): the module adds 69.7 M float32 parameters,
their gradients and two AdamW moments (4 x 279 MB = 1.1 GB, 推算) and no gradient or optimizer state for N's 1.72 G
parameters (F holds 3 x 6.9 GB for those): the step's peak is below F's measured one (推算). The checks and the
evaluation are the measured paths plus the rank-64 intermediate tensors (推算: small).

  python metrix/skeleton/skel_estimate.py
"""
import math
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SANDBOX = _HERE.parent / "sandbox"
for _p in (_HERE, _SANDBOX / "sb17", _SANDBOX / "sb16", _SANDBOX / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                      # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb4_estimate as EST4                 # noqa: E402
import sb16_estimate as E16                 # noqa: E402
import sb17_analysis as AN17                # noqa: E402  (the RAG DEV record is allowed to be read)

SD = SDD.SD
SEEDS = (101, 202)
CASES = ("EXPECTED", "SLOW", "LATEST")
ORDER = ("MODULE-101", "MODULE-202", "MODES")
COARSE = 6
S_MAX = {1: 160, 2: 200}
HOOK_FACTOR = 1.25                          # 假设: the scoring of a model with the module hung on, against N's
SLOW_STEPS = 1.5

# First estimates (seconds) before an operation kind has been measured once in the run (conservative).
FIRST_ESTIMATE = {"load": 120.0, "verify_n": 120.0, "probe": 30.0, "step_M8": 10.0, "check_coarse": 120.0,
                  "check_fine": 90.0, "check_other": 90.0, "check_end": 120.0, "state_sha": 120.0, "save": 120.0,
                  "verify_base": 180.0, "evaluation": 400.0, "evaluation_qa": 300.0, "d2prime": 150.0,
                  "gen_gsm8k": 300.0, "gen_ifeval": 300.0}


def measured():
    """sb16_estimate.measured plus E2B's fine / other checks and the RAG DEV-QA evaluation."""
    m, src = E16.measured()
    runs = [E16.e2b_run(k, s) for k in ("F-stage1", "F-rep4") for s in SEEDS]
    for kind in ("fine", "other"):
        m["check_%s" % kind] = E16._stats(c["event_seconds"] for r in runs for c in r["checks"]
                                          if c["check_kind"] == kind)
        src["check_%s" % kind] = "%s/<F-stage1|F-rep4>-<101|202>.json checks[] of kind %s" % (
            E16.rel(E16.E2B_RUNS), kind)
    AN17.allow_rag_record()
    rag = EST4.load_json(SD.E2B_RESULTS / AN17.RAG_RECORD)
    m["evaluation_qa"] = E16._stats([rag["step_info"]["seconds"]])
    src["evaluation_qa"] = "%s step_info.seconds (RAG DEV-QA evaluation: the longer of the two QA inputs)" % \
        E16.rel(SD.E2B_RESULTS / AN17.RAG_RECORD)
    return m, src


def e2b_schedule():
    """{seed: {stage: (switch step, stop step)}} of E2B's DEV run records (实测)."""
    out = {}
    for s in SEEDS:
        out[s] = {n: (E16.e2b_run(k, s)["stop"]["switch_step"], E16.e2b_run(k, s)["stop"]["stop_step"])
                  for n, k in ((1, "F-stage1"), (2, "F-rep4"))}
    return out


def schedules(case):
    """{seed: {stage: (switch step or None, stop step, reached)} or None (no stage 2)} (假设)."""
    out = {}
    for seed, st in e2b_schedule().items():
        row = {}
        for n in (1, 2):
            sw, stop = st[n]
            if case == "EXPECTED":
                row[n] = (sw, stop, True)
            elif case == "SLOW":
                sw2 = math.ceil(SLOW_STEPS * sw / COARSE) * COARSE
                row[n] = (sw2, min(max(math.ceil(SLOW_STEPS * stop), sw2 + 1), S_MAX[n]), True)
            elif case == "LATEST":
                row[n] = (sw, S_MAX[n], False) if n == 1 else None
            else:                               # WORST
                row[n] = (COARSE, S_MAX[n], True) if n == 1 else (0, S_MAX[n], True)
        out[seed] = row
    return out


def seconds_of(case, m):
    """{kind: (seconds, basis)}."""
    pick = "mean" if case == "EXPECTED" else "max"
    hook = 1.0 if case == "EXPECTED" else HOOK_FACTOR
    hb = "实测" if hook == 1.0 else "实测 x %.2f (假设: 钩子的开销)" % hook
    sec = {k: (m[k][pick], "实测") for k in ("load", "state_sha")}
    for k in ("check_coarse", "check_fine", "check_other", "check_end", "evaluation", "d2prime", "gen_gsm8k",
              "gen_ifeval"):
        sec[k] = (m[k][pick] * hook, hb)
    sec["evaluation_qa"] = (m["evaluation_qa"]["max"], "实测 (E2B 的 RAG DEV-QA；mode=base 的输入更短: 推算为上界)")
    sec["verify_n"] = (m["verify_n"]["mean"], "实测") if case == "EXPECTED" else (
        m["state_sha"]["max"], "实测 (SB4 state_sha: the same operation, the largest)")
    sec["verify_base"] = (sec["verify_n"][0] + 5.0, "推算 (N 的 state_sha256 实测 + 读 279 MB 文件 5 秒)")
    sec["step_M8"] = (max(m["step_stage1"][pick], m["step_rep4"][pick]), "实测 (E2B 的 F 步; B3: 上界, 见说明)")
    sec["probe"] = (2 * sec["step_M8"][0], "推算 (两次 8 句的前向, 不超过两步)")
    sec["save"] = (10.0, "推算 (写 279 MB 并算文件 sha256)")
    return sec


def stage_ops(sec, sw, stop, reached, zero_switch=False):
    """One stage: steps 1..stop; coarse checks at 6, 12, ... up to the switch; per-step checks after the switch (sw 0:
    from step 1); at the stop one other-batch scoring (REACHED) or one both-batch scoring (NEVER)."""
    o = []
    for q in range(1, stop + 1):
        o.append(("step_M8",) + sec["step_M8"])
        if sw is not None and q > sw:
            o.append(("check_fine",) + sec["check_fine"])
        elif q % COARSE == 0:
            o.append(("check_coarse",) + sec["check_coarse"])
    o.append((("check_other",) + sec["check_other"]) if reached else (("check_end",) + sec["check_end"]))
    return o


def measure_ops(sec):
    return E16.measure_ops(sec)


def run_ops(case, m, sched=None):
    """{unit: [(kind, seconds, basis)]} in run_skel.py's order of operations."""
    sec = seconds_of("SLOW" if case == "WORST" else case, m)
    sched = sched or schedules(case)
    ops = {}
    for i, seed in enumerate(SEEDS):
        o = [("load",) + sec["load"]] + ([("verify_n",) + sec["verify_n"]] if i == 0 else [])
        o += [("probe",) + sec["probe"]] * 2 + [("state_sha",) + sec["state_sha"]]
        for n in (1, 2):
            if sched[seed][n] is not None:
                o += stage_ops(sec, *sched[seed][n])
        o += [("state_sha",) + sec["state_sha"], ("probe",) + sec["probe"], ("save",) + sec["save"],
              ("probe",) + sec["probe"], ("verify_base",) + sec["verify_base"], ("probe",) + sec["probe"]]
        ops["MODULE-%d" % seed] = o + measure_ops(sec)
    ops["MODES"] = [("load",) + sec["load"], ("evaluation_qa",) + sec["evaluation_qa"],
                    ("evaluation_qa",) + sec["evaluation_qa"]]
    return ops


def simulate(ops):
    return EST4.simulate(ops, first=FIRST_ESTIMATE, order=ORDER)


def single_seed(case, m):
    """One seed per run (run_skel.py --only): {seed: the replay's rows} with that seed's unit alone (202: followed
    by MODES), each on its own 60-minute clock."""
    ops = run_ops(case, m)
    out = {}
    for i, seed in enumerate(SEEDS):
        name = "MODULE-%d" % seed
        o = list(ops[name])
        if i > 0:                               # its own run: N is verified at this run's first load
            o.insert(1, ops["MODULE-%d" % SEEDS[0]][1])
        order = (name,) + (("MODES",) if i > 0 else ())
        out[seed] = EST4.simulate({name: o, "MODES": ops["MODES"]}, first=FIRST_ESTIMATE, order=order)[0]
    return out


def totals(ops):
    by = {}
    for kind, s, *_ in ops:
        by[kind] = by.get(kind, 0.0) + s
    return by


def report():
    m, src = measured()
    L = [SD.SANDBOX_LABEL, "", "# SKEL-1 的时间与显存估算（B3；metrix/CLAUDE.md 第 12 节）", "",
         "运行环境：只读仓库里已有的 A100 记录做算术，不加载模型。每个数标明 实测 / 推算 / 假设。", "",
         "## 实测值（A100 80GB PCIe）", "", "| 操作 | 均值（秒） | 最大（秒） | 次数 | 出处 |", "|---|---|---|---|---|"]
    for k in ("step_stage1", "step_rep4", "check_coarse", "check_fine", "check_other", "check_end", "evaluation",
              "evaluation_qa", "d2prime", "gen_gsm8k", "gen_ifeval", "load", "verify_n", "state_sha"):
        L.append("| %s | %.3f | %.3f | %d | %s |" % (k, m[k]["mean"], m[k]["max"], m[k]["n"], src[k]))
    e2b = e2b_schedule()
    L += ["", "E2B 的 F（全参数）实测进度：" + "；".join(
        "种子 %d 阶段 1 第 %d 步转逐步检查、第 %d 步停，阶段 2 第 %d 步转、第 %d 步停" % (s, e2b[s][1][0], e2b[s][1][1],
                                                               e2b[s][2][0], e2b[s][2][1]) for s in SEEDS) + "。", "",
          "## 各情形（模块的进度是假设；没有这个配方的 LoRA 运行记录）", ""]
    answers = {}
    for case in CASES + ("WORST",):
        ops = run_ops(case, m)
        rows, clock = simulate(ops)
        sched = schedules(case)
        answers[case] = (rows, clock)
        L += ["### %s" % case, "",
              "进度（假设）：" + "；".join("种子 %d：%s" % (s, "，".join(
                  "阶段 %d %s" % (n, "不训练（阶段 1 为 NEVER）" if sched[s][n] is None else "第 %s 步转逐步检查、第 %d 步%s" % (
                      sched[s][n][0], sched[s][n][1], "停（REACHED）" if sched[s][n][2] else "到上限（NEVER）"))
                  for n in (1, 2))) for s in SEEDS), "",
              "| 单元 | 操作数 | 合计（秒） | 其中：训练步 | 训练中的检查 | sha256 / 探针 / 存取 | 四把尺子 | 按时间规则重放 | 结束时的钟（秒） |",
              "|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            by = totals(ops[r["model"]])
            g = lambda *ks: sum(by.get(k, 0.0) for k in ks)        # noqa: E731
            L.append("| %s | %d | %.0f | %.0f | %.0f | %.0f | %.0f | %s%s | %.0f |" % (
                r["model"], len(ops[r["model"]]), sum(by.values()), g("step_M8"),
                g("check_coarse", "check_fine", "check_other", "check_end"),
                g("load", "verify_n", "state_sha", "probe", "save", "verify_base"),
                g("evaluation", "evaluation_qa", "d2prime", "gen_gsm8k", "gen_ifeval"), r["status"],
                "" if not r["stop"] else "（%s）" % r["stop"], r["end_clock"]))
        total = sum(s for o in ops.values() for _, s, *_ in o)
        L += ["", "不受时间规则限制时的总和：%.0f 秒（%.1f 分钟）。" % (total, total / 60), ""]
    L += ["## 两个种子能否在 60 分钟内跑完", ""]
    for case in CASES + ("WORST",):
        rows, clock = answers[case]
        seeds_done = all(r["status"] == "DONE" for r in rows if r["model"].startswith("MODULE-"))
        L.append("- %s：两个种子%s（%s）；钟停在 %.0f 秒（%.1f 分钟）。" % (
            case, "跑完" if seeds_done else "**跑不完**", "，".join("%s %s" % (r["model"], r["status"]) for r in rows),
            clock, clock / 60))
    L += ["", "一个种子一次运行（`run_skel.py --only 101`、`--only 202`，各自 60 分钟的钟；结果用 "
          "`skel_analysis.py --merge` 合并）：", ""]
    for case in CASES + ("WORST",):
        one = single_seed(case, m)
        L.append("- %s：%s。" % (case, "；".join("种子 %d 的运行：%s" % (s, "，".join(
            "%s %s（钟 %.0f 秒）" % (r["model"], r["status"], r["end_clock"]) for r in rows))
            for s, rows in one.items())))
    mem = m["memory"]
    L += ["", "依据：步时间、检查、评测、生成均为 A100 实测；模块的步数与转换步为假设；钩子的开销 x %.2f 为假设；"
          "「模块的步不超过 F 的步」为推算。" % HOOK_FACTOR, "",
          "## 显存", "",
          "设备 %.1f GB，规则线 0.80 x = %.1f GB。SB6 / SB7 实测的保留峰值（GB）：%s。模块新增：69.7 M 个 float32 参数及其梯度与 "
          "AdamW 两个动量，约 4 x 279 MB = 1.1 GB（推算）；N 的 17.2 亿参数不建梯度、不进优化器，所以训练步的峰值低于 F 的实测值"
          "（推算）。判定用的量是 max_memory_reserved，它要防的是显存不足；两者是同一个量。" % (
              mem["total"] / 1e9, 0.8 * mem["total"] / 1e9,
              "，".join("%s %.1f" % (k, v / 1e9) for k, v in sorted(mem["peaks"].items())))]
    return "\n".join(L) + "\n"


def main():
    SD.install_test_guard()
    sys.stdout.write(report())
    return 0


if __name__ == "__main__":
    sys.exit(main())
