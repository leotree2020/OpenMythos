"""SANDBOX：不是证据

GPU-time, memory and disk estimate of the SKEL-2 run (metrix/skeleton/OWNER_MESSAGE_2.md part B4, B5;
metrix/CLAUDE.md section 12 items 1, 3, 6): the GPU seconds of every operation of run_skel2.py, each value marked
实测 (measured: the record it comes from) or 推算 (derived: the basis), the sum per unit, and a replay of the time
rules (sb4_estimate.simulate: no unit starts at 55 minutes or later; no operation starts that would end after 60
minutes by 1.5 x the largest time of its kind so far, FIRST_ESTIMATE before that) that answers whether the two
seeds and MODES fit in one 60-minute run.

Measured (all on NVIDIA A100 80GB PCIe; read only):
- SB16 (metrix/sandbox/sb16/results/sb16_result.json, the same model, the same replay): per unit the seconds of the
  load, N's state_sha256 at the first load (verify_n), the 131 / 130 training steps, the both-batch scoring
  (check_end), one state_sha256 of the trained model, E2B's full DEV evaluation; the whole run's GPU clock (855 s
  for the two seeds WITH the three rulers SKEL-2 does not repeat: D2', GSM8K, IFEval);
- E2B (metrix/e2b/results/runs/F-stage1-<seed>.json, F-rep4-<seed>.json: cost.gpu_seconds_save, .gpu_seconds_reload):
  train.save_checkpoint of the 6.88 GB float32 state dict (torch.save + state_sha256) and train.reload_checkpoint
  (torch.load + a model load + load_state_dict + state_sha256);
- SB6 / SB7 (units[].seconds.hash_file): the sha256 of a 6.88 GB checkpoint file read back;
- SKEL-1 (metrix/skeleton/results/only202/skel_result.json, the MODES unit): mode=base and mode=rag DEV-QA.
Derived (推算; no difference file has been made on the real model):
- save: E2B's save (the same torch.save of 6.88 GB of 4-byte values and one state_sha256-sized hash: here the hash is
  over the CPU difference tensors, there over the GPU state dict);
- reload (mode=module on a difference file): E2B's reload (torch.load of the same size + one state_sha256 of the
  model) + one more hash of 6.88 GB (the loaded tensors' module_state_sha256: taken as one state_sha) + the file's
  sha256 (hash_file) + one attach;
- delta_make (the int32 subtraction on the GPU and 6.88 GB moved to the CPU) and delta_apply (6.88 GB moved to the
  GPU and added / subtracted): each taken as one state_sha (which moves the same 6.88 GB to the CPU and hashes it:
  an upper value by this basis, not measured).
Memory (GPU): the measured peaks of SB16 (the training step and the evaluation) against the rule line 0.80 x the
device; new in SKEL-2: a second N on the GPU while the difference is made (trained 6.9 GB + N 6.9 GB + one
tensor's int32 temporaries, the largest tensor 1.24 GB: about 16.5 GB, 推算), below the measured training peak.
CPU memory: the difference (6.9 GB int32) is held once at a time (the made one is dropped before the file is read
back); hashing copies one tensor at a time (the largest 1.24 GB): below 16 GB (推算).
Disk: two difference files of about E2B's checkpoint size (6,882,432,207 bytes: the same number of 4-byte values;
推算 for the exact byte count) = 13.8 GB, plus the run's data directory; run_skel2.py refuses to start with less
than 2 x that size + 1 GB free in --work.

  python metrix/skeleton/skel2_estimate.py
"""
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SANDBOX = _HERE.parent / "sandbox"
for _p in (_HERE, _SANDBOX / "sb16", _SANDBOX / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                      # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb4_estimate as EST4                 # noqa: E402
import sb4_limits as LM                     # noqa: E402
import sb16_estimate as E16                 # noqa: E402

SD = SDD.SD
SEEDS = (101, 202)
ORDER = ("DELTA-101", "DELTA-202", "MODES")
SB16_RESULT = _SANDBOX / "sb16" / "results" / "sb16_result.json"
SKEL1_MODES = _HERE / "results" / "only202" / "skel_result.json"
CHECKPOINT_BYTES = 6_882_432_207            # E2B's float32 checkpoint (runs/F-stage1-101.json): 4 bytes per value
STATE_SHA_PER_UNIT = 5                      # trained, N (for the difference), taken off, hung on again, closed
APPLY_PER_UNIT = 2                          # taken off after the save; taken off at the end (the attach is in reload)

# First estimates (seconds) before an operation kind has been measured once in the run (conservative).
FIRST_ESTIMATE = {"load": 120.0, "verify_n": 120.0, "step_F8": 10.0, "check_end": 120.0, "state_sha": 120.0,
                  "delta_make": 120.0, "save": 120.0, "hash_file": 120.0, "delta_apply": 120.0, "reload": 240.0,
                  "evaluation": 400.0, "evaluation_qa": 300.0}


def measured():
    """({kind: {"mean", "max", "n"}}, {kind: source}, extras) of the measured operations (module docstring)."""
    m, src = {}, {}
    r16 = EST4.load_json(SB16_RESULT)
    units = [u for u in r16["units"] if str(u.get("name", "")).startswith("DIRECT-")]
    rel16 = E16.rel(SB16_RESULT)
    for kind in ("load", "check_end", "state_sha", "evaluation"):
        m[kind] = E16._stats(u["seconds"][kind] for u in units)
        src[kind] = "%s units[].seconds.%s" % (rel16, kind)
    m["verify_n"] = E16._stats(u["seconds"]["verify_n"] for u in units if "verify_n" in u["seconds"])
    src["verify_n"] = "%s units[].seconds.verify_n (the first load)" % rel16
    m["step_F8"] = E16._stats(e["step_seconds"] for u in units for st in u["stages"] for e in st["log"])
    src["step_F8"] = "%s units[].stages[].log[].step_seconds" % rel16
    runs = [E16.e2b_run(k, s) for k in ("F-stage1", "F-rep4") for s in SEEDS]
    m["save"] = E16._stats(r["cost"]["gpu_seconds_save"] for r in runs)
    src["save"] = "%s/<F-stage1|F-rep4>-<101|202>.json cost.gpu_seconds_save (train.save_checkpoint)" % E16.rel(
        E16.E2B_RUNS)
    m["e2b_reload"] = E16._stats(r["cost"]["gpu_seconds_reload"] for r in runs if r["cost"]["gpu_seconds_reload"])
    src["e2b_reload"] = "%s/F-rep4-<101|202>.json cost.gpu_seconds_reload (train.reload_checkpoint)" % E16.rel(
        E16.E2B_RUNS)
    r6, r7 = EST4.load_json(E16.SB6_RESULT), EST4.load_json(E16.SB7_RESULT)
    m["hash_file"] = E16._stats(u["seconds"]["hash_file"] for r in (r6, r7) for u in r["units"]
                                if "hash_file" in (u.get("seconds") or {}))
    src["hash_file"] = "%s, %s units[].seconds.hash_file" % (E16.rel(E16.SB6_RESULT), E16.rel(E16.SB7_RESULT))
    s1 = EST4.load_json(SKEL1_MODES)
    modes = next(u for u in s1["units"] if u.get("name") == "MODES")
    m["evaluation_qa"] = E16._stats(v["seconds"] for v in modes["modes"].values())
    src["evaluation_qa"] = "%s MODES modes.<base|rag>.seconds" % E16.rel(SKEL1_MODES)
    stops = {u["seed"]: (u["e2b"]["stop1"], u["e2b"]["stop2"]) for u in units}
    peaks = {k: v["max_memory_reserved"] for k, v in r16["memory_peaks"].items()}
    extras = {"stops": stops, "sb16_gpu_seconds": r16["gpu_seconds"],
              "sb16_unit_gpu_seconds": {u["name"]: u["gpu_seconds"] for u in units},
              "memory": {"total": r16["device"]["total_memory"], "peaks": peaks}, "device": r16["device"]["name"]}
    return m, src, extras


def seconds_of(m, pick):
    """{kind: (seconds, basis)}; `pick`: "mean" or "max" of the measured values."""
    sec = {k: (m[k][pick], "实测") for k in ("load", "verify_n", "step_F8", "check_end", "state_sha", "evaluation",
                                             "hash_file", "evaluation_qa")}
    sha = m["state_sha"][pick]
    sec["save"] = (m["save"][pick], "推算（E2B save_checkpoint 的实测：同样大小的 torch.save 与一次哈希）")
    sec["reload"] = (m["e2b_reload"][pick] + sha + m["hash_file"][pick] + sha,
                     "推算（E2B reload_checkpoint 的实测 + 一次 state_sha + 一次文件哈希 + 一次挂上）")
    sec["delta_make"] = (sha, "推算（按一次 state_sha 计：同样把 6.88 GB 搬到 CPU）")
    sec["delta_apply"] = (sha, "推算（按一次 state_sha 计：6.88 GB 搬到 GPU 并加减）")
    return sec


def unit_ops(seed, sec, stops, first):
    """The operations of DELTA-<seed> in run_skel2.unit_delta's order: [(kind, seconds, basis)]."""
    def op(kind):
        return (kind,) + sec[kind]
    ops = [op("load")] + ([op("verify_n")] if first else []) + [op("step_F8")] * sum(stops[seed]) + [op("check_end")]
    ops += [op("state_sha"), op("load"), op("state_sha"), op("delta_make"), op("save"), op("hash_file"),
            op("delta_apply"), op("state_sha"), op("reload"), op("state_sha"), op("evaluation"), op("delta_apply"),
            op("state_sha")]
    return ops


def run_ops(m, extras, pick):
    sec = seconds_of(m, pick)
    ops = {"DELTA-%d" % s: unit_ops(s, sec, extras["stops"], s == SEEDS[0]) for s in SEEDS}
    ops["MODES"] = [("load",) + sec["load"], ("evaluation_qa",) + sec["evaluation_qa"],
                    ("evaluation_qa",) + sec["evaluation_qa"]]
    return ops, sec


def simulate(ops):
    return EST4.simulate(ops, first=FIRST_ESTIMATE, order=ORDER)


def owner_reading(m, extras, pick="mean"):
    """B4 read literally: "the training by SB16's measurement (855 s for the two seeds)" = SB16's whole GPU clock
    (it holds the load, the steps, the scoring, one state_sha, the evaluation AND D2', GSM8K, IFEval, which SKEL-2
    does not repeat: an upper value), plus what SKEL-2 adds per seed and the MODES unit."""
    sec = seconds_of(m, pick)
    per_seed = ((STATE_SHA_PER_UNIT - 1) * sec["state_sha"][0] + sec["load"][0] + sec["delta_make"][0] +
                sec["save"][0] + sec["hash_file"][0] + APPLY_PER_UNIT * sec["delta_apply"][0] + sec["reload"][0])
    modes = sec["load"][0] + 2 * sec["evaluation_qa"][0]
    return {"sb16": extras["sb16_gpu_seconds"], "added_per_seed": per_seed, "modes": modes,
            "total": extras["sb16_gpu_seconds"] + len(SEEDS) * per_seed + modes}


def report():
    m, src, extras = measured()
    L = [SD.SANDBOX_LABEL, "", "# SKEL-2 估算（run_skel2.py：DELTA-101、DELTA-202、MODES；一次运行，GPU 时钟上限 60 分钟）", "",
         "每个数标明 实测（出处）或 推算（依据）。设备：%s（全部实测值来自这一型号）。" % extras["device"], "",
         "## 1. 各类操作的秒数", "", "| 操作 | 均值 | 最大 | 次数 n | 依据 |", "|---|---|---|---|---|"]
    mean, mx = seconds_of(m, "mean"), seconds_of(m, "max")
    for kind in ("load", "verify_n", "step_F8", "check_end", "state_sha", "delta_make", "save", "hash_file",
                 "delta_apply", "reload", "evaluation", "evaluation_qa"):
        n = m[kind]["n"] if kind in m else "—"
        basis = "实测：%s" % src[kind] if mean[kind][1] == "实测" else mean[kind][1]
        L.append("| %s | %.2f | %.2f | %s | %s |" % (kind, mean[kind][0], mx[kind][0], n, basis))
    L += ["", "E2B reload_checkpoint 的实测：均值 %.1f 秒（%s）。" % (m["e2b_reload"]["mean"], src["e2b_reload"]), "",
          "## 2. 每个单元的操作与合计（按 run_skel2.unit_delta 的顺序）", ""]
    answers = {}
    for pick, title in (("mean", "MEAN：每类操作取均值"), ("max", "MAX：每类操作取最大值")):
        ops, _ = run_ops(m, extras, pick)
        rows, clock = simulate(ops)
        answers[pick] = (rows, clock)
        L += ["### %s" % title, "", "| 单元 | 操作数 | 合计秒 | 时间规则重放的结果 | 结束时的钟 |", "|---|---|---|---|---|"]
        for r in rows:
            name = r["model"]
            L.append("| %s | %d | %.0f | %s%s | %.0f 秒（%.1f 分钟） |" % (
                name, len(ops[name]), sum(o[1] for o in ops[name]), r["status"],
                "" if not r["stop"] else "：%s" % r["stop"], r["end_clock"], r["end_clock"] / 60))
        L += [""]
    stops = extras["stops"]
    L += ["训练步数：种子 101 为 %d + %d 步，种子 202 为 %d + %d 步（SB16 记录的停止步，实测）。每个 DELTA 单元："
          "state_sha %d 次（训练后、求差用的 N、摘下后、重新挂上后、关闭后），delta_apply %d 次，load 2 次"
          "（训练用的 N、求差用的 N）。" % (stops[101] + stops[202] + (STATE_SHA_PER_UNIT, APPLY_PER_UNIT)), ""]
    own = owner_reading(m, extras)
    L += ["## 3. 按消息 B4 的字面（「训练按 SB16 实测（两个种子共 855 秒）」）", "",
          "SB16 的 855 秒是它整次运行的 GPU 时钟（实测 %.0f 秒），含 SKEL-2 不重测的 D2'、GSM8K、IFEval；训练步本身"
          "两个种子合计 %.0f 秒（实测）。照字面把 855 秒整个算进来是上界：%.0f + 2 × %.0f（每个种子新增的哈希、求差、"
          "保存、重新加载、挂摘；推算）+ %.0f（MODES）= **%.0f 秒（%.1f 分钟）**。" % (
              own["sb16"], sum(stops[s][0] + stops[s][1] for s in SEEDS) * m["step_F8"]["mean"], own["sb16"],
              own["added_per_seed"], own["modes"], own["total"], own["total"] / 60), ""]
    fits = all(r["status"] == "DONE" for pick in answers for r in answers[pick][0]) and own["total"] <= LM.HARD_SECONDS
    L += ["## 4. 结论", "",
          "两个种子加 MODES %s在一次 60 分钟内做完：MEAN 约 %.1f 分钟，MAX 约 %.1f 分钟，按 B4 字面的上界约 %.1f 分钟"
          "（第 55 分钟起不开始新单元的规则也不触发）。保存、重新加载、求差、挂摘的耗时是推算（没有在真实模型上做过"
          "差量文件）；每类操作第一次执行前用的保守初值见 FIRST_ESTIMATE（单项最大 400 秒），不影响结论。" % (
              "能" if fits else "**不能**", answers["mean"][1] / 60, answers["max"][1] / 60, own["total"] / 60), ""]
    mem = extras["memory"]
    line = 0.80 * mem["total"]
    L += ["## 5. 显存、内存、磁盘", "",
          "- 显存（实测：SB16 的 memory_peaks，max_memory_reserved）：%s；规则线 0.80 × %.1f GB = %.1f GB。SKEL-2 "
          "新增的路径：求差时 GPU 上同时有训练后的模型与第二个 N（6.9 + 6.9 GB，加上单个张量的 int32 临时量，最大的"
          "张量 1.24 GB），约 16.5 GB（推算），低于实测的训练峰值。" % (
              "；".join("%s %.1f GB" % (k, v / 1e9) for k, v in sorted(mem["peaks"].items())
                        if k in ("step_F8", "evaluation", "check_end", "state_sha", "load")),
              mem["total"] / 1e9, line / 1e9),
          "- CPU 内存（推算）：差量张量 6.9 GB（int32，同一时刻只持有一份：求出的那份在重新读文件之前释放）；哈希时"
          "一次复制一个张量（最大 1.24 GB）。低于 16 GB；手册要求内存 >= 32 GB。不保存 N 的副本。",
          "- 磁盘：两个差量文件各约 %d 字节（推算：与 E2B 的 float32 checkpoint 同为每值 4 字节；确切字节数由运行"
          "记录），合计约 %.1f GB；run_skel2.py 在 --work 可用空间小于 2 × %d + 10^9 字节时拒绝开始。" % (
              CHECKPOINT_BYTES, 2 * CHECKPOINT_BYTES / 1e9, CHECKPOINT_BYTES)]
    return "\n".join(L) + "\n"


def main():
    SD.install_test_guard()
    sys.stdout.write(report())
    return 0


if __name__ == "__main__":
    sys.exit(main())
