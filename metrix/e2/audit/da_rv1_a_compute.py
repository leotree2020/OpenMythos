"""data-auditor, revision round 1 (METRIX-E2 "修订(唯一一次)", staged tree 237cdcf2), item A: revision item 5.

Independent recomputation of every compute number of the revised protocol (sections 13, 15, header, ST7 / ST11)
from the protocol formula and constants, the v1b preflight record and the SB1 record, under the revised rules:
  stage 1: S_max 180, worst case a check every 3 steps from step 3 (60 checks);
  stage 2: F-seq 150, F-rep4 300, F-rep1 180, A-seq 150, a check every 3 steps from step 3;
  stage 3 (F-cons): 150, every 3 steps from step 3;  Z: 30 steps, 3 checks.
Expected: SB1 steps (sb1_result.json), checks counted with the revised rule; F-rep1 63 steps, F-cons 78 steps.
H: smallest multiple of 0.5 h with upper <= 0.875 H, also with t_chk = 1.15 x 15.93 s; must be <= 12 h.
kappa: my own round-1 RAG recomputation (da_r1_h_rag_values.json, token counts), also compared with
e2_selfcheck_values.json rag.kappa_rag_over_plain.

My own code only: it does not import, call or copy any Executor code (e2_compute_estimate*.py, e2_selfcheck.py,
metrix/e1-v1b/src). The Executor's stdout (audit/e2_compute_estimate_rev_stdout.txt) is only parsed for comparison.
No model weights, no TEST, no network. Run from anywhere:
  /tmp/claude-0/s/078273899723/scratchpad/venv/bin/python -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv1_a_compute.py
"""
import hashlib
import itertools
import json
import math
import platform
import re
import socket
import subprocess
from fractions import Fraction as Fr

REPO = "/home/user/OpenMythos"
TREE = "237cdcf21fd829cad58510fe264714ba5c1da97a"     # staged tree under review
FAILS = []


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, check=True).stdout


def tree_bytes(path):
    b = git("show", f"{TREE}:{path}")
    with open(f"{REPO}/{path}", "rb") as f:
        w = f.read()
    if b != w:
        FAILS.append("worktree != staged tree: " + path)
    return b


def cmp(label, got, want, tag="Executor/protocol", width=74):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<{width}} {got}  {'== ' + tag if ok else 'MISMATCH; ' + tag + ': ' + repr(want)}")
    return ok


HALF, STOP = Fr(1, 2), Fr(4, 5)


def stage1_checks(a0, a_at, s_max):
    """Protocol 6.2 stage 1 (unchanged) and 6.3 item 5, written from the text."""
    if a0 >= STOP:
        return [], 0
    out, fine = [], a0 >= HALF
    q = 3 if fine else 12
    while q <= s_max:
        out.append(q)
        a = a_at(q)
        if a >= STOP:
            return out, q
        if not fine and a >= HALF:
            fine = True
        q = q + 3 if fine else q + 12
    return out, s_max


def stage23_checks(a0, a_at, s_max):
    """Protocol 6.2 stages 2 and 3 (revised): q in {3, 6, 9, ...} from step 3 until the stop; 6.3 item 5."""
    if a0 >= STOP:
        return [], 0
    out = []
    for q in range(3, s_max + 1, 3):
        out.append(q)
        if a_at(q) >= STOP:
            return out, q
    return out, s_max


def max_checks(rule, s_max):
    """Maximum number of checks over all cases (a0 class x first step with a >= 1/2 x first step with a >= 4/5)."""
    best, arg = 0, None
    cands = [None] + list(range(3, s_max + 1, 3))
    for a0, qh, qs in itertools.product((Fr(0), HALF, STOP), cands, cands):
        if qh is not None and qs is not None and qs < qh:
            continue

        def a_at(q, qh=qh, qs=qs):
            if qs is not None and q >= qs:
                return STOP
            if qh is not None and q >= qh:
                return HALF
            return Fr(0)
        n = len(rule(a0, a_at, s_max)[0])
        if n > best:
            best, arg = n, (str(a0), qh, qs)
    return best, arg


def main():
    print("data-auditor rv1 item A (revision item 5, compute); host", socket.gethostname(), "; python",
          platform.python_version(), "; CPU only; no model, no TEST")
    print("staged tree", TREE, "; HEAD", git("rev-parse", "HEAD").decode().strip())

    arm_all = json.loads(tree_bytes("metrix/e2/ARM_SPACE.json"))
    arm = arm_all["compute"]
    proto = tree_bytes("metrix/e2/METRIX_E2_PROTOCOL.md").decode("utf-8")
    est = tree_bytes("metrix/e2/audit/e2_compute_estimate_rev_stdout.txt").decode("utf-8")
    pf_b = tree_bytes("metrix/e1-v1b/results/preflight_record.json")
    sb_b = tree_bytes("metrix/sandbox/sb1/results/sb1_result.json")
    print("  preflight_record.json sha256", hashlib.sha256(pf_b).hexdigest(),
          "; last commit touching it:", git("log", "-1", "--format=%h %s", "--", "metrix/e1-v1b/results/preflight_record.json").decode().strip())
    print("  sb1_result.json sha256", hashlib.sha256(sb_b).hexdigest())
    pf = json.loads(pf_b)["preflight"]
    sbr = json.loads(sb_b)
    mine_rag = json.loads(tree_bytes("metrix/e2/audit/da_r1_h_rag_values.json"))
    exe_vals = json.loads(tree_bytes("metrix/e2/audit/e2_selfcheck_values.json"))

    # ------------------------------------------------------------------ A0 constants
    print("\n== A0. constants (v1b preflight_record.json preflight.measured_seconds) and kappa")
    t = {k: pf["measured_seconds"][k] for k in ("t_F", "t_A", "t_chk", "t_ev", "t_load", "t_save", "t_reload", "G")}
    for k, v in t.items():
        print(f"    {k:<9}{v!r}")
        cmp(f"{k} vs ARM_SPACE compute.constants_seconds", v, arm["constants_seconds"][k])
    tok = mine_rag["tokens"]
    kappa = tok["full_rag"] / tok["full_plain"]
    print(f"    kappa (mine: RAG input tokens / plain input tokens on DEV = {tok['full_rag']} / {tok['full_plain']}) = {kappa!r}")
    cmp("kappa (mine, 6 d.p.) vs ARM_SPACE compute.kappa_rag", round(kappa, 6), arm["kappa_rag"])
    cmp("kappa (mine, 6 d.p.) vs e2_selfcheck_values.json rag.kappa_rag_over_plain", f"{kappa:.6f}",
        exe_vals["rag"]["kappa_rag_over_plain"])
    cmp("kappa token counts vs e2_selfcheck_values.json (rag, plain)", (tok["full_rag"], tok["full_plain"]),
        (exe_vals["rag"]["rag_input_tokens_dev"], exe_vals["rag"]["plain_input_tokens_dev"]))
    s13 = proto[proto.index("## 13."):proto.index("## 14.")]
    cmp("protocol 13 constants line", "t_F 0.2075、t_A 0.3490、t_chk 15.9327、t_ev 122.3338(完整评测)、t_load 5.5233、"
        "t_save 18.9085、t_reload 20.5857、G 689.56" in s13, True)
    cmp("protocol 13 kappa (4 d.p.)", f"κ = {kappa:.4f}(第 8 节)" in s13, True)
    cmp("protocol 13 formula (TEST 1.26 x t_ev, RAG kappa / 1.5 kappa)",
        "E = [ G + n_load·t_load + n_reload·t_reload + n_save·t_save + n_F·t_F + n_A·t_A + n_chk·t_chk + n_ev·t_ev + "
        "n_rag_dev·κ·t_ev + n_test·1.26·t_ev + n_rag_test·1.5·κ·t_ev ] / 3600" in s13, True)

    def hours(n, tchk=None):
        tc = t["t_chk"] if tchk is None else tchk
        s = (n.get("G", 0) * t["G"] + n.get("load", 0) * t["t_load"] + n.get("reload", 0) * t["t_reload"]
             + n.get("save", 0) * t["t_save"] + n.get("F", 0) * t["t_F"] + n.get("A", 0) * t["t_A"]
             + n.get("chk", 0) * tc + n.get("ev", 0) * t["t_ev"] + n.get("rag_dev", 0) * kappa * t["t_ev"]
             + n.get("test", 0) * 1.26 * t["t_ev"] + n.get("rag_test", 0) * 1.5 * kappa * t["t_ev"])
        return s / 3600

    # ------------------------------------------------------------------ A1 the rules
    print("\n== A1. checks per training run under the revised rules (maximum over all cases, brute force)")
    smax = {"F-stage1": 180, "A-stage1": 180, "F-seq": 150, "F-rep4": 300, "F-rep1": 180, "A-seq": 150, "F-cons": 150}
    rule_of = {"F-stage1": stage1_checks, "A-stage1": stage1_checks}
    up_runs = {}
    for name, s in smax.items():
        rule = rule_of.get(name, stage23_checks)
        best, arg = max_checks(rule, s)
        up_runs[name] = (s, best)
        print(f"    {name:<9} {'stage 1 rule ' if rule is stage1_checks else 'stage 2/3 rule'} S_max {s:>3}: max checks "
              f"{best} (e.g. a0 {arg[0]}, a >= 1/2 from {arg[1]}, a >= 4/5 from {arg[2]}); S_max/3 = {s // 3}")
        cmp(f"  {name} worst-case checks == S_max / 3", best, s // 3)
    lo = len(stage1_checks(Fr(0), lambda q: HALF, 180)[0])
    print(f"    (stage 1 with a0 < 1/2 and a >= 1/2 at q = 12: {lo} checks; never >= 1/2: "
          f"{len(stage1_checks(Fr(0), lambda q: Fr(0), 180)[0])}; the upper bound uses the a0 >= 1/2 case, 60)")
    cmp("stage-1 S_max 180 is a multiple of 12 and 3", (180 % 12, 180 % 3), (0, 0))
    cmp("stage-2/3 S_max 150, 300, 180 are multiples of 3", [s % 3 for s in (150, 300, 180)], [0, 0, 0])
    zchk = len(arm_all["references"]["Z"]["checks"])
    cmp("Z checks (ARM_SPACE references.Z.checks = [12, 24, 30])", arm_all["references"]["Z"]["checks"], [12, 24, 30])

    # ------------------------------------------------------------------ A2 upper counts
    U = {
        "1": {"G": 1, "load": 1, "ev": 1, "rag_dev": 1},
        "2": {"F": 3 * 180 + 3 * 30, "chk": 3 * up_runs["F-stage1"][1] + 3 * zchk, "ev": 3, "load": 3, "reload": 3, "save": 3},
        "3": {"F": 3 * 150, "chk": 3 * up_runs["F-seq"][1], "ev": 3, "reload": 3, "save": 3},
        "4": {"F": 3 * 300, "chk": 3 * up_runs["F-rep4"][1], "ev": 3, "reload": 3, "save": 3},
        "5": {"F": 3 * 180, "chk": 3 * up_runs["F-rep1"][1], "ev": 3, "reload": 3, "save": 3},
        "6": {"F": 3 * 150, "chk": 3 * up_runs["F-cons"][1], "ev": 3, "reload": 3, "save": 3},
        "7": {"A": 3 * (180 + 150), "chk": 3 * (up_runs["A-stage1"][1] + up_runs["A-seq"][1]), "ev": 6, "load": 9,
              "reload": 3, "save": 6},
        "8": {},
        "TEST": {"load": 1, "reload": 21, "test": 22, "rag_test": 1},
    }
    tot = {}
    for seg in U.values():
        for k, v in seg.items():
            tot[k] = tot.get(k, 0) + v
    keys = ("G", "load", "reload", "save", "F", "A", "chk", "ev", "rag_dev", "test", "rag_test")
    print("\n== A2. upper-bound counts (own derivation, protocol 12 / 13) vs ARM_SPACE compute.upper_counts and protocol 13")
    for k in keys:
        cmp(f"n_{k}", tot.get(k, 0), arm["upper_counts"][k])
    print("    chk by segment:", {s: U[s].get("chk", 0) for s in U})
    up_txt = (f"n_load {tot['load']}(N 1、F 阶段 1 3、A 9(模型与两个阶段的 base 副本)、TEST 的 N 1)、n_reload {tot['reload']}"
              f"(段 2–7 共 18、TEST 21)、n_save {tot['save']}、n_F {tot['F']:,}、n_A {tot['A']:,}、n_chk {tot['chk']:,}、"
              f"n_ev {tot['ev']}、n_rag_dev {tot['rag_dev']}、n_test {tot['test']}(N 与 21 个 checkpoint)、n_rag_test {tot['rag_test']}")
    cmp("protocol 13 upper counts sentence (own values)", up_txt in s13, True)
    cmp("protocol 13 upper: S_max/3 (180 -> 60, 150 -> 50, 300 -> 100); Z 30 steps 3 checks",
        "每次的检查次数 S_max/3(180 → 60、150 → 50、300 → 100);Z 30 步 3 次检查(第 8 节)" in s13, True)

    # ------------------------------------------------------------------ A3 expected counts
    print("\n== A3. expected runs: SB1 steps (sb1_result.json), checks counted with the revised rules")
    arms = {a["arm"]: a for a in sbr["arms"]}

    def sb_checks(arm_name, stage):
        return {c["step"]: (Fr(c["acq1"]), Fr(c["acq2"])) for c in arms[arm_name]["checks"] if c["stage"] == stage}

    def reached(arm_name, stage):
        return arms[arm_name]["stages"][str(stage)]["reached_step"]
    n_acq1 = Fr(sbr["n_evaluation"]["acq1"])
    exp_runs = {}
    # stage 1: SB1 checked at 12, 24, 36, then every 6. The revised E2 stage-1 rule checks 12, 24, 36, ... until the
    # first a >= 1/2 (q0), then every 3. SB1's coarse checks are at the same steps (12, 24, 36), so q0 is read from SB1;
    # the stop step is SB1's reached step (protocol 13: "每次训练的步数取第 S 节的 SB1 值").
    for name, sarm in (("F-stage1", "F-seq"), ("A-stage1", "A-seq")):
        ch = sb_checks(sarm, 1)
        s_star = reached(sarm, 1)
        q0 = next(q for q in (12, 24, 36, 48, 60) if ch[q][0] >= HALF)
        a_at = (lambda q, q0=q0, s=s_star: STOP if q >= s else (HALF if q >= q0 else Fr(0)))
        chks, stop = stage1_checks(n_acq1, a_at, 180)
        exp_runs[name] = (stop, len(chks))
        print(f"    {name:<9} a0 = SB1 N Acq1 {n_acq1} (< 1/2); SB1 coarse values {[str(ch[q][0]) for q in (12, 24, 36)]} -> q0 {q0} "
              f"(SB1 q0 {arms[sarm]['stages']['1']['q0']}); s* = SB1 reached step {s_star} (Acq1 {ch[s_star][0]} = "
              f"{float(ch[s_star][0]):.4f}); checks {chks[:4]} ... {chks[-1]} -> {len(chks)}")
    for name, sarm, stage in (("F-seq", "F-seq", 2), ("F-rep4", "F-replay", 2), ("A-seq", "A-seq", 2)):
        s_star = reached(sarm, stage)
        chks, stop = stage23_checks(Fr(0), lambda q, s=s_star: STOP if q >= s else Fr(0), smax[name])
        exp_runs[name] = (stop, len(chks))
        print(f"    {name:<9} SB1 {sarm} stage 2 reached step {s_star} (Acq2 {sb_checks(sarm, 2)[s_star][1]}); "
              f"revised stage-2 checks 3..{stop} -> {len(chks)}")
    need = Fr(54 * 8, 7)
    q = 3
    while q < need:
        q += 3
    exp_runs["F-rep1"] = (q, len(stage23_checks(Fr(0), lambda x, s=q: STOP if x >= s else Fr(0), 180)[0]))
    print(f"    F-rep1    assumption (protocol 13): as many batch-2 sentences as F-seq: 54 x 8 / 7 = {float(need):.3f} -> first "
          f"check step >= that: {q}; checks {exp_runs['F-rep1'][1]}")
    exp_runs["F-cons"] = (78, len(stage23_checks(Fr(29, 48), lambda x: STOP if x >= 78 else Fr(29, 48), 150)[0]))
    print(f"    F-cons    assumption (protocol 13): 78 steps (as F stage 1); stage-3 checks every 3 from 3 -> "
          f"{exp_runs['F-cons'][1]} (a0 = SB1 F-seq end Acq1 {sb_checks('F-seq', 2)[reached('F-seq', 2)][0]} < 4/5: trains)")
    want_exp = {"F-stage1": (78, 17), "F-seq": (54, 18), "F-rep4": (126, 42), "A-stage1": (60, 11), "A-seq": (42, 14),
                "F-rep1": (63, 21), "F-cons": (78, 26)}
    for k, v in want_exp.items():
        cmp(f"expected {k} (steps, checks) vs protocol 13 / ARM_SPACE expected_basis", exp_runs[k], v)
    exp_txt = (f"F 阶段 1 {exp_runs['F-stage1'][0]} 步 {exp_runs['F-stage1'][1]} 次;F-seq {exp_runs['F-seq'][0]} 步 "
               f"{exp_runs['F-seq'][1]} 次;F-rep4 {exp_runs['F-rep4'][0]} 步 {exp_runs['F-rep4'][1]} 次;A 阶段 1 "
               f"{exp_runs['A-stage1'][0]} 步 {exp_runs['A-stage1'][1]} 次;A-seq {exp_runs['A-seq'][0]} 步 {exp_runs['A-seq'][1]} 次")
    cmp("protocol 13 expected sentence (own values)", exp_txt in s13, True)
    cmp("protocol 13 F-rep1 / F-cons assumptions (own values)",
        f"分别假定 {exp_runs['F-rep1'][0]} 步 {exp_runs['F-rep1'][1]} 次(读到与 F-seq 相同数量的批 2 句子)与 "
        f"{exp_runs['F-cons'][0]} 步 {exp_runs['F-cons'][1]} 次(步数同 F 阶段 1)" in s13, True)
    cmp("ARM_SPACE compute.expected_basis numbers",
        re.findall(r"\d+", arm["expected_basis"]),
        ["1", "13", "1", "78", "17", "54", "18", "4", "126", "42", "1", "60", "11", "42", "14", "1", "63", "21", "78", "26"])
    E = {
        "1": U["1"],
        "2": {"F": 3 * exp_runs["F-stage1"][0] + 3 * 30, "chk": 3 * exp_runs["F-stage1"][1] + 3 * zchk, "ev": 3, "load": 3,
              "reload": 3, "save": 3},
        "3": {"F": 3 * exp_runs["F-seq"][0], "chk": 3 * exp_runs["F-seq"][1], "ev": 3, "reload": 3, "save": 3},
        "4": {"F": 3 * exp_runs["F-rep4"][0], "chk": 3 * exp_runs["F-rep4"][1], "ev": 3, "reload": 3, "save": 3},
        "5": {"F": 3 * exp_runs["F-rep1"][0], "chk": 3 * exp_runs["F-rep1"][1], "ev": 3, "reload": 3, "save": 3},
        "6": {"F": 3 * exp_runs["F-cons"][0], "chk": 3 * exp_runs["F-cons"][1], "ev": 3, "reload": 3, "save": 3},
        "7": {"A": 3 * (exp_runs["A-stage1"][0] + exp_runs["A-seq"][0]),
              "chk": 3 * (exp_runs["A-stage1"][1] + exp_runs["A-seq"][1]), "ev": 6, "load": 9, "reload": 3, "save": 6},
        "8": {},
        "TEST": U["TEST"],
    }
    etot = {}
    for seg in E.values():
        for k, v in seg.items():
            etot[k] = etot.get(k, 0) + v

    # ------------------------------------------------------------------ A4 hours
    print("\n== A4. hours per segment (protocol 13 formula, own evaluation)")
    seg_up = {s: hours(U[s]) for s in U}
    seg_ex = {s: hours(E[s]) for s in E}
    up_tot, ex_tot = sum(seg_up.values()), sum(seg_ex.values())
    for s in U:
        print(f"    segment {s:<5} upper {seg_up[s]:8.5f} h  expected {seg_ex[s]:8.5f} h")
        cmp(f"  segment {s} (upper, expected) 3 d.p. vs ARM_SPACE upper_hours / expected_hours",
            (round(seg_up[s], 3), round(seg_ex[s], 3)), (arm["upper_hours"][s], arm["expected_hours"][s]))
    print(f"    total upper {up_tot:.6f} h; total expected {ex_tot:.6f} h")
    cmp("total (upper, expected) 3 d.p. vs ARM_SPACE", (round(up_tot, 3), round(ex_tot, 3)),
        (arm["upper_hours"]["total"], arm["expected_hours"]["total"]))
    # report only (rounding of a displayed table, not a comparison with an Executor value)
    print(f"    (info) sum of the 3-d.p. segment values: upper {sum(round(v, 3) for v in seg_up.values()):.3f}, expected "
          f"{sum(round(v, 3) for v in seg_ex.values()):.3f}; the totals rounded: {up_tot:.3f}, {ex_tot:.3f} "
          f"(a table column of rounded values need not add up to the rounded total)")
    rows = dict((m.group(1), (m.group(2), m.group(3))) for m in
                re.finditer(r"^  \| (段 \d|TEST|合计)[^|]*\| \**([\d.]+)\** \| \**([\d.]+)\** \|$", s13, re.M))
    for s in U:
        key = "TEST" if s == "TEST" else f"段 {s}"
        want = ("0", "0") if s == "8" else (f"{seg_up[s]:.3f}", f"{seg_ex[s]:.3f}")
        cmp(f"protocol 13 table row {key}", rows.get(key), want)
    cmp("protocol 13 table row 合计", rows.get("合计"), (f"{up_tot:.3f}", f"{ex_tot:.3f}"))
    share = tot["chk"] * t["t_chk"] / (up_tot * 3600)
    print(f"    share of the checks in the upper bound: {tot['chk']} x {t['t_chk']:.4f} s / {up_tot * 3600:.1f} s = {100 * share:.3f}%")
    cmp("protocol 13 share sentence", f"上限中学习量检查占 {100 * share:.1f}%" in s13, True)
    cmp("protocol 13 expected 2 d.p. sentence", f"预期值 {ex_tot:.2f} 小时(撰写时 4.07 小时" in s13, True)
    print("    expected counts (own):", json.dumps(dict(sorted(etot.items()))))

    # ------------------------------------------------------------------ A5 H
    print("\n== A5. H (revision item 5): smallest multiple of 0.5 h with upper <= 0.875 H, also at t_chk = 1.15 x 15.93 s")
    t115 = 1.15 * 15.93
    t115m = 1.15 * t["t_chk"]
    up115 = hours(tot, t115)
    up115m = hours(tot, t115m)
    h1 = math.ceil(up_tot / 0.875 / 0.5) * 0.5
    h2 = math.ceil(up115 / 0.875 / 0.5) * 0.5
    h2m = math.ceil(up115m / 0.875 / 0.5) * 0.5
    H = max(h1, h2)
    print(f"    condition 1: {up_tot:.4f} / 0.875 = {up_tot / 0.875:.4f} -> {h1}")
    print(f"    condition 2: t_chk = 1.15 x 15.93 = {t115:.4f} s: upper {up115:.4f} / 0.875 = {up115 / 0.875:.4f} -> {h2}")
    print(f"    (variant)    t_chk = 1.15 x {t['t_chk']:.6f} = {t115m:.6f} s: upper {up115m:.4f} / 0.875 = {up115m / 0.875:.4f} -> {h2m}")
    print(f"    H = {H}; H <= 12 h: {H <= 12}; 0.875 x H = {0.875 * H}")
    cmp("H (own) vs ARM_SPACE gpu.H_hours", H, arm_all["gpu"]["H_hours"])
    cmp("H <= 12 h (Owner limit)", H <= 12, True)
    cmp("variant t_chk 1.15 x measured gives the same H", h2m, H)
    bound = 0.875 * H
    m1, m2, m2b = bound - up_tot, bound - up115m, bound - up115
    tchk_be = (bound * 3600 - (up_tot * 3600 - tot["chk"] * t["t_chk"])) / tot["chk"]
    print(f"    ST11 bound {bound}; margins: measured t_chk {m1:.4f} h; 1.15 x measured {m2:.4f} h; 1.15 x 15.93 {m2b:.4f} h")
    print(f"    t_chk at which the upper bound reaches the ST11 bound: {tchk_be:.4f} s = {tchk_be / t['t_chk']:.4f} x measured")
    cmp("ARM_SPACE gpu.ST11_bound", arm_all["gpu"]["ST11_bound"], f"0.875 x H = {bound} h")
    cmp("ARM_SPACE ST11_margin_hours_at_H_11_0 (measured, 1.15 x measured)",
        (arm["ST11_margin_hours_at_H_11_0"]["measured_t_chk"], arm["ST11_margin_hours_at_H_11_0"]["t_chk_x_1_15"]),
        (round(m1, 3), round(m2, 3)))
    cmp("ARM_SPACE t_chk_reaching_the_ST11_bound_seconds", arm["t_chk_reaching_the_ST11_bound_seconds"], round(tchk_be, 3))
    cmp("ARM_SPACE compute.H_rule text",
        arm["H_rule"], "smallest multiple of 0.5 h with upper <= 0.875 x H, also with t_chk = 1.15 x 15.93 s (revision item 5): "
        f"{up_tot:.3f} / 0.875 = {up_tot / 0.875:.3f} -> {h1}; with t_chk {t115:.2f} s upper {up115:.3f} h / 0.875 = "
        f"{up115 / 0.875:.3f} -> {h2}; H = {H} h (Owner limit 12 h)")
    cmp("ARM_SPACE compute.upper_rule numbers", re.findall(r"\d+(?:\.\d+)?", arm["upper_rule"]),
        ["3", "3", "2", "3", "6.2", "1", "0", "0.50", "3", "180", "60", "150", "50", "300", "100", "30", "3"])  # "0" from "a0"
    s_h = ("上限 {:.3f} 小时 / 0.875 = {:.3f} → {:.1f};t_chk = 1.15 × 15.93 = {:.2f} 秒时上限 {:.3f} 小时 / 0.875 = {:.3f} → {:.1f}"
           "(t_chk 取 1.15 × 实测 15.9327 秒时上限 {:.3f} 小时,同为 {:.1f})。**H = {:.1f} 小时**(不超过 12 小时);ST7 = {:.1f} 小时;"
           "ST11 界限 = 0.875 × {:.1f} = {:.3f} 小时。余量:按 v1b 的实测常数 {:.3f} 小时,t_chk 为 1.15 倍时 {:.3f} 小时;其它常数如 v1b 时,"
           "上限达到界限的 t_chk 为 {:.2f} 秒(v1b 实测的 {:.3f} 倍)").format(
        up_tot, up_tot / 0.875, h1, t115, up115, up115 / 0.875, h2, up115m, h2m, H, H, H, bound, m1, m2, tchk_be,
        tchk_be / t["t_chk"])
    cmp("protocol 13 H paragraph (own values, margin with 1.15 x measured)", s_h in s13, True)
    if s_h not in s13:
        print("      own sentence:", s_h)
    # header, ST7 / ST11, section 15, ARM_SPACE stop codes
    head = proto[:proto.index("## S.")]
    cmp("protocol header 待决字段: H, ST7, ST11", f"H = {H} 小时(ST7 = {H} 小时;ST11 界限 = 0.875 × {H} = {bound:.3f} 小时" in head, True)
    s112 = proto[proto.index("### 11.2"):proto.index("### 11.3")]
    cmp("protocol 11.2 ST7 / ST11", f"ST7:上限为 H = {H} 小时(第 13、15 节)。ST11:界限为 0.875 × H = {bound:.3f} 小时" in s112, True)
    s15 = proto[proto.index("## 15."):proto.index("## 16.")]
    cmp("protocol 15 row 1", f"**H = {H} 小时**;ST7 = {H} 小时;ST11 界限 {bound:.3f} 小时(第 13 节:上限 {up_tot:.3f} 小时、预期 "
        f"{ex_tot:.3f} 小时;撰写时的建议值 12.5 小时按撰写时的上限 10.850 小时算出,不再适用)" in s15, True)
    cmp("protocol 15 item 5", f"5. 第 13 节 H:按修订第 5 项的规则为 {H} 小时。" in s15, True)
    cmp("ARM_SPACE stop_codes.ST7", arm_all["stop_codes"]["ST7"], f"cumulative GPU time > H = {H} h")
    cmp("ARM_SPACE stop_codes.ST11", arm_all["stop_codes"]["ST11"], f"preflight estimate > 0.875 x H = {bound} h")

    # ------------------------------------------------------------------ A6 Z sensitivity, segment T, disk
    print("\n== A6. Z every 3 steps (sensitivity), segment T, disk")
    zt = dict(tot, chk=tot["chk"] + 3 * (10 - zchk))
    uz, uzm, uzb = hours(zt), hours(zt, t115m), hours(zt, t115)
    print(f"    Z with 10 checks per seed: n_chk {zt['chk']}; upper {uz:.4f} h; 1.15 x measured {uzm:.4f} h; 1.15 x 15.93 {uzb:.4f} h;"
          f" all <= {bound}: {max(uz, uzm, uzb) <= bound}")
    cmp("protocol 13 Z sensitivity sentence (1.15 x measured)",
        f"若 Z 也每 3 步检查(每个种子 10 次),上限 {uz:.3f} 小时,t_chk 为 1.15 倍时 {uzm:.3f} 小时,都在界限之内" in s13, True)
    trial = {"load": 5, "F": 12 + 12 + 4 * 12 + 12, "A": 12 + 12, "chk": 2 + 4 * 2 + 2 + 2 + 2, "save": 3,
             "reload": 4 + 1 + 1 + 1, "ev": 3, "rag_dev": 1, "test": 1}
    th = hours(trial)
    print(f"    segment T terms (own, from protocol 12 segment T: checks at 6 and 12): {json.dumps(trial)} -> {th:.4f} h")
    cmp("segment T hours (3 d.p.) vs ARM_SPACE compute.trial_hours", round(th, 3), arm["trial_hours"])
    cmp("protocol 13 segment T sentence", f"估计 {th:.3f} 小时(5 次加载、84 个 F 步与 24 个 A 步、16 次检查、3 次保存、7 次重载、"
        "3 次完整评测、1 次 RAG DEV 评测、1 次 TEST 代码路径评测),不计入 H,上限 0.5 小时(ST20)" in s13, True)
    n_ck = 7 * 3 + 1 + 3
    gb = round(n_ck * 6.88, 1)
    sugg = math.ceil(gb * 1.2 / 50) * 50
    print(f"    disk: {n_ck} checkpoints x 6.88 GB = {gb} GB; x 1.2 = {gb * 1.2:.2f} -> {sugg} GB; v1b checkpoint bytes "
          f"{pf['checkpoint']['bytes']} = {pf['checkpoint']['bytes'] / 1e9:.3f} GB")
    cmp("ARM_SPACE compute.disk", (arm["disk"]["checkpoints"], arm["disk"]["gb_each"], arm["disk"]["total_gb"],
                                    arm["disk"]["suggestion_gb"]), (n_ck, 6.88, gb, sugg))
    cmp("protocol 13 disk sentence", f"最多 {n_ck} 个:正式运行 21 个(F 阶段 1、F-seq、F-rep4、F-rep1、F-cons、A 阶段 1、A-seq 各 3)、"
        f"预检 1 个、试跑 3 个,共 {gb} GB;建议租用 **≥ {sugg} GB**(× 1.2,向上取到 50 GB;修订后重算:checkpoint 的个数不变,建议值不变)" in s13, True)

    # ------------------------------------------------------------------ A7 Executor stdout
    print("\n== A7. audit/e2_compute_estimate_rev_stdout.txt (Executor) vs my values")
    for k in ("t_F", "t_A", "t_chk", "t_ev", "t_load", "t_save", "t_reload", "G"):
        m = re.search(rf"^  {k}\s+([\d.]+)$", est, re.M)
        cmp(f"constant {k} (6 d.p.)", m.group(1) if m else None, f"{t[k]:.6f}", tag="Executor stdout")
    m = re.search(r"^  kappa\s+([\d.]+)$", est, re.M)
    cmp("kappa (6 d.p.)", m.group(1) if m else None, f"{kappa:.6f}", tag="Executor stdout")
    for nm in smax:
        m = re.search(rf"^  {re.escape(nm)}\s+stage \d\s+upper\s+(\d+) steps,\s+(\d+) checks \| expected\s+(\d+) steps,\s+(\d+) checks",
                      est, re.M)
        cmp(f"run line {nm} (upper steps, checks | expected steps, checks)", tuple(int(x) for x in m.groups()) if m else None,
            (up_runs[nm][0], up_runs[nm][1], exp_runs[nm][0], exp_runs[nm][1]), tag="Executor stdout")
    m = re.search(r"^Upper-bound counts .*?: (\{.*\})$", est, re.M)
    cmp("upper-bound counts", json.loads(m.group(1)) if m else None, {k: tot.get(k, 0) for k in keys}, tag="Executor stdout")
    m = re.search(r"^Expected counts .*?: +(\{.*\})$", est, re.M)
    cmp("expected counts", json.loads(m.group(1)) if m else None, {k: etot.get(k, 0) for k in keys}, tag="Executor stdout")
    seg_re = {"1": r"^1 data", "2": r"^2 F stage", "3": r"^3 F-seq", "4": r"^4 F-rep4", "5": r"^5 F-rep1", "6": r"^6 F-cons",
              "7": r"^7 A-seq", "8": r"^8 selection", "TEST": r"^TEST \(after", "total": r"^total \(H"}
    for s, rx in seg_re.items():
        m = re.search(rx + r".*?\s(\d+\.\d{3})\s+(\d+\.\d{3})", est, re.M)
        want = (round(up_tot, 3), round(ex_tot, 3)) if s == "total" else (round(seg_up[s], 3), round(seg_ex[s], 3))
        cmp(f"segment line {s} (upper, expected)", (float(m.group(1)), float(m.group(2))) if m else None, want, tag="Executor stdout")
        if s in U:
            mt = re.search(rx + r".*upper terms (\{.*\})", est, re.M)
            cmp(f"segment line {s} upper terms", json.loads(mt.group(1)) if mt else None, U[s], tag="Executor stdout")
    m = re.search(r"share of the checks in the upper bound: ([\d.]+)%", est)
    cmp("share line", m.group(1) if m else None, f"{100 * share:.1f}", tag="Executor stdout")
    m = re.search(r"condition 1: upper ([\d.]+) h / 0\.875 = ([\d.]+) h -> smallest H ([\d.]+) h", est)
    cmp("condition 1 line", m.groups() if m else None, (f"{up_tot:.4f}", f"{up_tot / 0.875:.4f}", f"{h1}"), tag="Executor stdout")
    m = re.search(r"condition 2 \(t_chk = 1\.15 x 15\.93 = ([\d.]+) s\): upper ([\d.]+) h / 0\.875 = ([\d.]+) h -> smallest H ([\d.]+) h", est)
    cmp("condition 2 line (15.93)", m.groups() if m else None, (f"{t115:.6f}", f"{up115:.4f}", f"{up115 / 0.875:.4f}", f"{h2}"),
        tag="Executor stdout")
    m = re.search(r"condition 2 \(t_chk = 1\.15 x 15\.932718 = ([\d.]+) s\): upper ([\d.]+) h / 0\.875 = ([\d.]+) h -> smallest H ([\d.]+) h", est)
    cmp("condition 2 line (measured)", m.groups() if m else None,
        (f"{t115m:.6f}", f"{up115m:.4f}", f"{up115m / 0.875:.4f}", f"{h2m}"), tag="Executor stdout")
    m = re.search(r"H = ([\d.]+) h \(Owner limit 12\.0 h: within\)", est)
    cmp("H line", m.group(1) if m else None, f"{H}", tag="Executor stdout")
    m = re.search(r"ST7 = ([\d.]+) h; ST11 bound 0\.875 x [\d.]+ = ([\d.]+) h", est)
    cmp("ST7 / ST11 line", m.groups() if m else None, (f"{H}", f"{bound:.4f}"), tag="Executor stdout")
    m = re.search(r"at the measured t_chk: ([\d.]+) h; at 1\.15 x t_chk: ([\d.]+) h", est)
    cmp("margin line", m.groups() if m else None, (f"{m1:.4f}", f"{m2:.4f}"), tag="Executor stdout")
    m = re.search(r"reaches the ST11 bound at t_chk = ([\d.]+) s \(([\d.]+) x", est)
    cmp("t_chk at the bound line", m.groups() if m else None, (f"{tchk_be:.4f}", f"{tchk_be / t['t_chk']:.3f}"), tag="Executor stdout")
    m = re.search(r"upper ([\d.]+) h \(<= 9\.6250: (\w+)\); with 1\.15 x t_chk ([\d.]+) h \(<= 9\.6250: (\w+)\)", est)
    cmp("Z sensitivity line", m.groups() if m else None, (f"{uz:.4f}", "True", f"{uzm:.4f}", "True"), tag="Executor stdout")
    m = re.search(r"GPU trial .*terms (\{.*\}) -> ([\d.]+) h", est)
    cmp("segment T line", (json.loads(m.group(1)), m.group(2)) if m else None, (trial, f"{th:.3f}"), tag="Executor stdout")
    m = re.search(r"= (\d+) x ([\d.]+) GB = ([\d.]+) GB; suggestion >= (\d+) GB", est)
    cmp("disk line", m.groups() if m else None, (str(n_ck), "6.88", f"{gb}", str(sugg)), tag="Executor stdout")
    for nm, s in (("F-stage1", 78), ("A-stage1", 60), ("F-seq", 54), ("F-rep4", 126), ("A-seq", 42)):
        m = re.search(rf"^  {re.escape(nm)}\s+S_max (\d+)\s+SB1\s+(\d+)\s+ratio ([\d.]+)$", est, re.M)
        cmp(f"S_max / SB1 line {nm}", m.groups() if m else None, (str(smax[nm]), str(s), f"{smax[nm] / s:.3f}"), tag="Executor stdout")

    print("\nITEM A RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + "; ".join(FAILS))


if __name__ == "__main__":
    main()
