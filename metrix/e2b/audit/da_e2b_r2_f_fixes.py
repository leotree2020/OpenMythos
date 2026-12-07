"""data-auditor, METRIX-E2B staged tree round 2, R6: are the two round-1 BLOCK items fixed correctly?

  1. ARM_SPACE.json compute.constants_seconds: every constant (t_fine included) equals its source record rounded to the
     JSON value's own number of decimals; no round-1 value is left anywhere in the E2B files.
  2. The margin (0.875 H - upper with both check times x 1.15) is 0.419 in protocol 13, protocol 15,
     ARM_SPACE.json compute.margin_hours and E2B_CHANGES.md, and the written arithmetic holds.
  3. Every other computed hour figure is unchanged: the round-1 and round-2 trees differ in ARM_SPACE.json only in the
     five fixed leaves; the protocol lines differ only by the margin figure (and the ST24 cell, not an hour figure);
     the hours recomputed with the record constants, the round-1 JSON constants and the round-2 JSON constants agree
     at the 3 decimals written.

Sources: metrix/e2/results/preflight_record.json preflight.measured_seconds; metrix/sandbox/sb2/results/sb2_result.json
(SANDBOX, the measured basis for the check times). Hour model: my own R3 code (da_e2b_r2_c_compute, a copy of my
round-1 script). No Executor code is imported, called or copied.

Run: python3 -I -B /home/user/OpenMythos/metrix/e2b/audit/da_e2b_r2_f_fixes.py
"""
import json
import re
import statistics
import sys
from decimal import Decimal

sys.path.insert(0, "/home/user/OpenMythos/metrix/e2b/audit")
import da_e2b_r2_lib as L  # noqa: E402  (my own helper module)
import da_e2b_r2_c_compute as C  # noqa: E402  (my own R3 script; main() is not run on import)

E2B_FILES = ["metrix/e2b/METRIX_E2B_PROTOCOL.md", "metrix/e2b/ARM_SPACE.json", "metrix/e2b/DATA_MANIFEST.json",
             "metrix/e2b/SPLIT_MANIFEST.json", "metrix/e2b/DAMAGE_MANIFEST.json", "metrix/e2b/reports/E2B_CHANGES.md"]
CKEYS = ["t_F", "t_A", "t_coarse", "t_fine", "t_ev", "t_load", "t_save", "t_reload", "G"]


def decimals(x):
    r = repr(x)
    return len(r.split(".")[1]) if "." in r else 0


def leaf_diffs(a, b, p=""):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in list(a) + [k for k in b if k not in a]:
            q = f"{p}.{k}" if p else k
            out += leaf_diffs(a.get(k, "<absent>"), b.get(k, "<absent>"), q) if (k in a and k in b) else [q]
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += leaf_diffs(x, y, f"{p}.{i}")
        return out
    return [] if (a == b and type(a) is type(b)) else [p]


def get(o, path):
    for k in path.split("."):
        o = o[int(k)] if isinstance(o, list) else o[k]
    return o


def hours_all(c, runs):
    """Every hour figure of protocol 13 / ARM_SPACE compute from constants c (my R3 model)."""
    smax = L.SMAX
    st_list = ["F-stage1", "F-seq.stage2", "F-rep4.stage2", "F-rep1.stage2", "F-cons.stage3", "A-stage1", "A-seq.stage2"]
    steps = {s: [smax[s]] * C.SEEDS for s in st_list}
    seg_u = C.build_plan(steps, {s: [0] * C.SEEDS for s in st_list}, {s: [smax[s] + 1] * C.SEEDS for s in st_list})
    out = {}
    for name, fc in (("upper", 1.0), ("upper115", 1.15)):
        out[name] = {s: C.seconds(seg_u[s], c, fc, fc) / 3600 for s in C.SEGS}
        out[name]["total"] = sum(out[name][s] for s in C.SEGS)
    exp_runs = {}
    for r in runs:
        b = L.replay(r["a0"], L.T[L.STAGE_NO[r["stage"]]], smax[r["stage"]], L.sb2_target_by_step(r))[0]
        s_end = b["s_star"] if b["s_star"] is not None else b["s_star_candidates"][-1]
        exp_runs[r["run"]] = (r["stage"], b["coarse"], s_end - b["switch"], s_end)
    pick = {"F-stage1": ["F-stage1-707", "F-stage1-808", "F-stage1-909"]}
    for st in st_list[1:]:
        pick[st] = [k for k, v in exp_runs.items() if v[0] == st] * 3
    seg_e = C.build_plan({s: [exp_runs[r][3] for r in pick[s]] for s in st_list},
                         {s: [exp_runs[r][1] for r in pick[s]] for s in st_list},
                         {s: [exp_runs[r][2] + 1 for r in pick[s]] for s in st_list})
    out["expected"] = {s: C.seconds(seg_e[s], c) / 3600 for s in C.SEGS}
    out["expected"]["total"] = sum(out["expected"][s] for s in C.SEGS)
    up, up115 = out["upper"]["total"], out["upper115"]["total"]
    H = C.H_of(up, up115)
    tot = C.total(seg_u)
    chk = (tot["coarse"] * c["t_coarse"] + tot["fine"] * c["t_fine"]) / 3600
    bound = 0.875 * H
    trial_s = (5 * c["t_load"] + 84 * c["t_F"] + 24 * c["t_A"] + 16 * c["t_coarse"] + 35 * c["t_fine"] + 3 * c["t_save"]
               + 7 * c["t_reload"] + 3 * c["t_ev"] + c["kappa"] * c["t_ev"] + 1.26 * c["t_ev"])
    gs = L.load(L.TRIAL)["gpu_seconds"]
    out["scalars"] = {"H": H, "bound": bound, "margin_x115": bound - up115, "margin_measured": bound - up,
                      "factor": (bound - (up - chk)) / chk, "share": chk / up, "trial": trial_s / 3600,
                      "trial_e2_measured": (gs + 35 * c["t_fine"]) / 3600, "p1_seconds": 21 * c["t_fine"]}
    return out


def r3(h):
    """The figures at the decimals written in protocol 13 / ARM_SPACE."""
    d = {f"{k}.{s}": round(h[k][s], 3) for k in ("upper", "upper115", "expected") for s in C.SEGS + ["total"]}
    sc = h["scalars"]
    d.update({"H": sc["H"], "bound": sc["bound"], "margin_x115": round(sc["margin_x115"], 3),
              "margin_seconds": round(sc["margin_x115"] * 3600), "margin_measured": round(sc["margin_measured"], 3),
              "factor": round(sc["factor"], 3), "share%": round(100 * sc["share"], 1), "trial": round(sc["trial"], 3),
              "trial_e2_measured": round(sc["trial_e2_measured"], 3), "p1_seconds": round(sc["p1_seconds"], 1)})
    return d


def main():
    L.header("R6 (data-auditor, E2B r2): the two round-1 BLOCK items (constants; margin 0.419) and the unchanged hours")
    prot = L.tree_text("metrix/e2b/METRIX_E2B_PROTOCOL.md").decode()
    arm = json.loads(L.tree_text("metrix/e2b/ARM_SPACE.json"))
    arm1 = json.loads(L.r1_text("metrix/e2b/ARM_SPACE.json"))
    ch = L.tree_text("metrix/e2b/reports/E2B_CHANGES.md").decode()
    sb2, runs = L.sb2_runs()

    # ---------------------------------------------------------------- 1. constants
    print("== 1. compute.constants_seconds against the source records (rounded to the JSON value's own decimals) ==")
    pf = L.load(L.PREFLIGHT)["preflight"]["measured_seconds"]
    secs = {"check_full": [], "check_target": [], "check_other": []}
    for r in runs:
        for c_ in r["checks"]:
            secs[c_["kind"]].append(c_["seconds"])
    rec = {k: pf[k] for k in ("t_F", "t_A", "t_ev", "t_load", "t_save", "t_reload", "G")}
    rec["t_coarse"] = max(secs["check_full"])
    rec["t_fine"] = statistics.fmean(secs["check_target"])
    src = {k: "metrix/e2/results/preflight_record.json preflight.measured_seconds." + k for k in pf}
    src["t_coarse"] = f"sb2_result.json: max of the {len(secs['check_full'])} coarse checks (check_full)"
    src["t_fine"] = f"sb2_result.json: mean of the {len(secs['check_target'])} target-batch checks (check_target)"
    cs, cs1 = arm["compute"]["constants_seconds"], arm1["compute"]["constants_seconds"]
    print(f"  {'key':<9} {'record':>22} {'dec':>3} {'record rounded':>15} {'JSON r2':>12} {'JSON r1':>12}  source")
    for k in CKEYS:
        d = decimals(cs[k])
        rr = round(rec[k], d)
        print(f"  {k:<9} {rec[k]!r:>22} {d:>3} {rr!r:>15} {cs[k]!r:>12} {cs1[k]!r:>12}  {src[k]}")
        L.cmp(f"constants_seconds.{k}: record rounded to {d} decimals == JSON (round 2)", rr, cs[k], "ARM_SPACE r2")
    changed = [k for k in CKEYS if cs[k] != cs1[k]]
    print(f"  changed between round 1 and round 2: {changed}")
    L.cmp("constants changed between the trees", changed, ["t_F", "t_A", "t_coarse", "t_fine"], "R1_HANDLING 已修 (BLOCK 1 + t_fine)")
    L.has("constants source names the counts", cs["source"], f"the maximum of the {len(secs['check_full'])} coarse checks; t_fine: the same file, the mean of the {len(secs['check_target'])} target-batch checks", "ARM_SPACE constants_seconds.source")
    L.has("protocol 13 constants at 4 decimals (coarse, fine)", prot,
          f"粗检 t_coarse {rec['t_coarse']:.4f}(SB2 {len(secs['check_full'])} 次粗检的最大值);逐步检查 t_fine {rec['t_fine']:.4f}")
    L.has("protocol 13 constants at 4 decimals (preflight)", prot,
          f"t_F {rec['t_F']:.4f}、t_A {rec['t_A']:.4f}、t_ev {rec['t_ev']:.4f}(完整评测)、t_load {rec['t_load']:.4f}、t_save {rec['t_save']:.4f}、t_reload {rec['t_reload']:.4f}、G {rec['G']:.4f}")
    # E2B_CHANGES.md part 3: the compute block's new value carries the round-2 constants
    p3 = ch[ch.index("## 3. 四个 JSON"):ch.index("## 4. `metrix/CLAUDE.md`")]
    blk = re.search(r"### ARM_SPACE\.json `compute`[^\n]*\n\n原值:\n\n```text\n.*?\n```\n\n新值:\n\n```text\n(.*?)\n```", p3, re.S)
    newv = json.loads(blk.group(1)) if blk else None
    print(f"  E2B_CHANGES.md part 3 `compute` new value found: {newv is not None}")
    L.cmp("E2B_CHANGES.md part 3 compute new value == ARM_SPACE r2 compute", newv == arm["compute"], True, "E2B_CHANGES.md part 3")
    # stale round-1 values anywhere in the E2B files
    stale = {"t_F r1": repr(cs1["t_F"]), "t_A r1": repr(cs1["t_A"]), "t_coarse r1": repr(cs1["t_coarse"]),
             "t_fine r1 (JSON form)": f'"t_fine": {cs1["t_fine"]!r},'}
    for lab, needle in stale.items():
        hits = {f: L.tree_text(f).decode().count(needle) for f in E2B_FILES}
        tot = sum(hits.values())
        print(f"  round-1 value {lab} «{needle}» in the E2B files: {tot} {({k: v for k, v in hits.items() if v}) or ''}")
        L.cmp(f"no round-1 {lab} left", tot, 0, "E2B files")

    # ---------------------------------------------------------------- 2. margin
    print()
    print("== 2. the margin 0.875 H - upper (both check times x 1.15) ==")
    c_rec = dict(rec, kappa=float(f"{arm['compute']['kappa_rag']:.6f}"))
    h_rec = hours_all(c_rec, runs)
    sc = h_rec["scalars"]
    up115 = h_rec["upper115"]["total"]
    m = sc["margin_x115"]
    print(f"  H {sc['H']}; bound {sc['bound']}; upper x1.15 {up115!r} h; margin {m!r} h = {m * 3600:.1f} s; 3 decimals {m:.3f}")
    a, b, d = Decimal(f"{sc['bound']:.3f}"), Decimal(f"{up115:.3f}"), Decimal(f"{m:.3f}")
    print(f"  written arithmetic: {a} - {b} = {a - b} ; written result {d}; holds: {a - b == d}")
    L.cmp("margin at 3 decimals (records)", f"{m:.3f}", "0.419", "R1_HANDLING (0.419)")
    L.cmp("written arithmetic 10.500 - 10.081 == written margin", (str(a), str(b), str(a - b), a - b == d), ("10.500", "10.081", "0.419", True), "protocol 13")
    s13 = f"0.875 × H − 两种检查各乘 1.15 时的上限 = {a} − {b} = {m:.3f} 小时({m * 3600:,.0f} 秒)"
    s15 = f"预期 {h_rec['expected']['total']:.3f} 小时;余量 {m:.3f} 小时)"
    L.has("protocol 13 margin", prot, s13)
    L.has("protocol 15 margin", prot, s15)
    L.cmp("ARM_SPACE compute.margin_hours.checks_x_1_15", arm["compute"]["margin_hours"]["checks_x_1_15"], round(m, 3), "mine")
    L.cmp("ARM_SPACE compute.margin_hours.measured (unchanged)", arm["compute"]["margin_hours"]["measured"], round(sc["margin_measured"], 3), "mine")
    L.has("E2B_CHANGES.md 13 margin (part 1, 1.44 new text)", ch, s13, "E2B_CHANGES.md")
    L.has("E2B_CHANGES.md 15 margin (part 1, 1.46 new text)", ch, s15, "E2B_CHANGES.md")
    L.cmp("E2B_CHANGES.md part 3 compute.margin_hours", (newv or {}).get("margin_hours"),
          {"checks_x_1_15": round(m, 3), "measured": round(sc["margin_measured"], 3)}, "mine")
    for f in E2B_FILES:
        t = L.tree_text(f).decode()
        print(f"  {f}: '0.420' occurs {t.count('0.420')} time(s); '余量 0.4' occurs {t.count('余量 0.4')}; '\"checks_x_1_15\": 0.42,' occurs {t.count(chr(34) + 'checks_x_1_15' + chr(34) + ': 0.42,')}")
        L.cmp(f"{f}: no '0.420' left", t.count("0.420"), 0, "E2B files")
    allm = re.findall(r"余量[^0-9]{0,40}?([0-9]+\.[0-9]+) 小时", prot)
    print(f"  protocol: every '余量 ... N 小时' figure: {allm}")
    L.cmp("protocol margin figures", sorted(set(allm)), ["0.419"], "protocol 13 / 15")

    # ---------------------------------------------------------------- 3. other hours unchanged
    print()
    print("== 3. other computed hours unchanged ==")
    ld = leaf_diffs(arm1, arm)
    print(f"  ARM_SPACE.json leaves differing between round 1 and round 2: {ld}")
    L.cmp("ARM_SPACE leaf differences r1 -> r2", ld, ["compute.constants_seconds.t_F", "compute.constants_seconds.t_A",
          "compute.constants_seconds.t_coarse", "compute.constants_seconds.t_fine", "compute.margin_hours.checks_x_1_15"], "R1_HANDLING 已修")
    for k in ("upper_hours", "upper_hours_checks_x_1_15", "expected_hours", "trial_hours", "trial_hours_from_e2_measured",
              "check_time_factor_reaching_the_ST11_bound", "upper_counts", "H_rule"):
        same = arm1["compute"][k] == arm["compute"][k]
        L.cmp(f"compute.{k} identical in both trees", same, True, "round 1")
    L.cmp("gpu block identical in both trees", arm1["gpu"] == arm["gpu"], True, "round 1")
    for f in ("DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"):
        L.cmp(f"{f} identical in both trees", L.r1_text(f"metrix/e2b/{f}") == L.tree_text(f"metrix/e2b/{f}"), True, "round 1")
    p1l = L.r1_text("metrix/e2b/METRIX_E2B_PROTOCOL.md").decode().split("\n")
    p2l = prot.split("\n")
    L.cmp("protocol line count r1 == r2", len(p1l), len(p2l), "round 1")
    dl = [i for i, (x, y) in enumerate(zip(p1l, p2l)) if x != y]
    print(f"  protocol lines differing (1-based): {[i + 1 for i in dl]}")
    kinds = []
    for i in dl:
        x, y = p1l[i], p2l[i]
        if x.replace("0.420 小时", "0.419 小时") == y and x.count("0.420 小时") == 1:
            kinds.append((i + 1, "margin 0.420 -> 0.419 only"))
        elif x.startswith("| ST24(Z 的条件不满足) |") and y.startswith("| ST24(Z 的条件不满足) |"):
            cx, cy = x.split(" | "), y.split(" | ")
            nums_x = re.findall(r"\d+(?:\.\d+)?", " | ".join(cx[:-1]))
            nums_y = re.findall(r"\d+(?:\.\d+)?", " | ".join(cy[:-1]))
            ok = cx[:-1] == cy[:-1] and nums_x == nums_y and "小时" not in cy[-1]
            kinds.append((i + 1, f"ST24 row: first three cells identical {cx[:-1] == cy[:-1]}; last cell has no hour figure {'小时' not in cy[-1]}" + ("" if ok else " (UNEXPECTED)")))
        else:
            kinds.append((i + 1, "UNEXPECTED"))
    for k in kinds:
        print(f"    line {k[0]}: {k[1]}")
    L.cmp("protocol changes r1 -> r2 are the margin figure (x2) and the ST24 cell", [k[1].split(":")[0] for k in kinds],
          ["ST24 row", "margin 0.420 -> 0.419 only", "margin 0.420 -> 0.419 only"], "R1_HANDLING 已修")
    # recompute with three constant sets
    c_j2 = dict(c_rec, **{k: cs[k] for k in CKEYS})
    c_j1 = dict(c_rec, **{k: cs1[k] for k in CKEYS})
    R = {"records": r3(h_rec), "JSON r1": r3(hours_all(c_j1, runs)), "JSON r2": r3(hours_all(c_j2, runs))}
    keys = list(R["records"])
    print(f"  {'figure':<24} {'records':>10} {'JSON r1':>10} {'JSON r2':>10}")
    for k in keys:
        print(f"  {k:<24} {R['records'][k]!r:>10} {R['JSON r1'][k]!r:>10} {R['JSON r2'][k]!r:>10}")
    L.cmp("all figures equal with record / r1 JSON / r2 JSON constants", R["JSON r1"] == R["records"] and R["JSON r2"] == R["records"], True, "3 decimals")
    want = {f"{k}.{s}": arm["compute"][j][s] for k, j in (("upper", "upper_hours"), ("upper115", "upper_hours_checks_x_1_15"), ("expected", "expected_hours")) for s in C.SEGS + ["total"]}
    got = {k: R["records"][k] for k in want}
    L.cmp("segment hours == ARM_SPACE r2 (and r1, identical)", got, want, "ARM_SPACE compute")
    L.cmp("trial hours, factor, H == ARM_SPACE", (R["records"]["trial"], R["records"]["trial_e2_measured"], R["records"]["factor"], R["records"]["H"]),
          (arm["compute"]["trial_hours"], arm["compute"]["trial_hours_from_e2_measured"], arm["compute"]["check_time_factor_reaching_the_ST11_bound"], arm["gpu"]["H_hours"]), "ARM_SPACE")
    L.cmp("Executor stdout identical in both trees", L.r1_text(L.EXEC_STDOUT) == L.tree_text(L.EXEC_STDOUT), True, "round 1")


if __name__ == "__main__":
    L.run_main(main)
