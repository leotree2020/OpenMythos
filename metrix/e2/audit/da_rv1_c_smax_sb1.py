"""data-auditor, revision round 1 (METRIX-E2 "修订(唯一一次)", staged tree 237cdcf2), item C: revision items 1 and 2.

S_max against the SB1 steps (ratios >= 2.3; F-rep1 and F-cons have no SB1 arm), the numbers of the section-S reason
(F-seq stage 2 steps 24 -> 36: Acq2 9/80 -> 17/30; the rise every 6 steps afterwards), the other SB1 numbers of the
section-S table rows that the revision rewrote, and the overshoot bounds 204/240 = 0.85 and 216/240 = 0.90.
Values read from metrix/sandbox/sb1/results/sb1_result.json (SANDBOX, not evidence; used only as the protocol uses it)
and compared with the protocol text, ARM_SPACE.json and the Executor's stdout (staged tree).
My own code only; no Executor code. CPU only, no model, no TEST. Run:
  /tmp/claude-0/s/078273899723/scratchpad/venv/bin/python -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv1_c_smax_sb1.py
"""
import json
import re
import subprocess
from fractions import Fraction as Fr

REPO = "/home/user/OpenMythos"
TREE = "237cdcf21fd829cad58510fe264714ba5c1da97a"
FAILS = []


def cmp(label, got, want, tag="protocol/Executor", width=80):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<{width}} {got}  {'== ' + tag if ok else 'MISMATCH; ' + tag + ': ' + repr(want)}")
    return ok


def tree_text(path):
    b = subprocess.run(["git", "-C", REPO, "show", f"{TREE}:{path}"], capture_output=True, check=True).stdout
    with open(f"{REPO}/{path}", "rb") as f:
        if f.read() != b:
            FAILS.append("worktree != staged tree: " + path)
    return b.decode("utf-8")


def main():
    print("data-auditor rv1 item C (revision items 1 and 2: S_max, SB1 numbers, tolerances); staged tree", TREE)
    sbr = json.loads(tree_text("metrix/sandbox/sb1/results/sb1_result.json"))
    print("  SB1 label:", sbr["label"], "; seed(s):", sorted({a["seed"] for a in sbr["arms"]}), "; arms:", [a["arm"] for a in sbr["arms"]])
    arms = {a["arm"]: a for a in sbr["arms"]}
    proto = tree_text("metrix/e2/METRIX_E2_PROTOCOL.md")
    arm = json.loads(tree_text("metrix/e2/ARM_SPACE.json"))
    est = tree_text("metrix/e2/audit/e2_compute_estimate_rev_stdout.txt")
    sS = proto[proto.index("## S."):proto.index("## 0.")]
    s52 = proto[proto.index("### 5.2"):proto.index("### 5.3")]
    s63 = proto[proto.index("### 6.3"):proto.index("## 7.")]

    def ck(a, stage):
        return {c["step"]: (Fr(c["acq1"]), Fr(c["acq2"])) for c in arms[a]["checks"] if c["stage"] == stage}

    # ------------------------------------------------------------------ C1 SB1 steps
    print("\n== C1. SB1 reached steps (sb1_result.json arms[*].stages[*].reached_step)")
    sb = {"F stage 1": arms["F-seq"]["stages"]["1"]["reached_step"], "A stage 1": arms["A-seq"]["stages"]["1"]["reached_step"],
          "F-seq stage 2": arms["F-seq"]["stages"]["2"]["reached_step"],
          "F-replay (4 + 4) stage 2": arms["F-replay"]["stages"]["2"]["reached_step"],
          "A-seq stage 2": arms["A-seq"]["stages"]["2"]["reached_step"]}
    for k, v in sb.items():
        print(f"    {k:<26} {v}")
    cmp("F-replay stage 1 reached step equals F-seq's (shared stage 1 in SB1)", arms["F-replay"]["stages"]["1"]["reached_step"], sb["F stage 1"])
    cmp("SB1 steps (F1, A1, F-seq, F-rep4 = F-replay 4 + 4, A-seq)", tuple(sb.values()), (78, 60, 54, 126, 42))
    note = [n for n in sbr["notes"] if n.startswith("F-replay stage 2")]
    print("    F-replay 'replay' field:", json.dumps(arms["F-replay"]["replay"]), "; SB1 note:", note)
    cmp("SB1 F-replay is the 4 + 4 replay arm (replay true; note '4 sentences of batch 2 + 4 of batch 1')",
        (arms["F-replay"]["replay"], any("4 sentences of batch 2 + 4 of batch 1" in n for n in note)), (True, True))
    s1F, s1A = ck("F-seq", 1)[78][0], ck("A-seq", 1)[60][0]
    cmp("section S table: F 78 步(0.8208);A 60 步(0.8417)", f"F {sb['F stage 1']} 步({float(s1F):.4f});A {sb['A stage 1']} 步({float(s1A):.4f})"
        in sS, True)
    cmp("section S table: F-seq 54 步;A-seq 42 步;每批 4 + 4 的复习 126 步",
        f"F-seq {sb['F-seq stage 2']} 步;A-seq {sb['A-seq stage 2']} 步;每批 4 + 4 的复习 {sb['F-replay (4 + 4) stage 2']} 步" in sS, True)

    # ------------------------------------------------------------------ C2 S_max ratios
    print("\n== C2. S_max (revised) / SB1 steps (all must be >= 2.3; F-rep1 and F-cons have no SB1 arm)")
    smax_json = {"F-stage1": arm["stages"]["F-stage1"]["S_max"], "A-stage1": arm["stages"]["A-stage1"]["S_max"],
                 "F-seq": arm["stages"]["F-seq.stage2"]["S_max"], "F-rep4": arm["stages"]["F-rep4.stage2"]["S_max"],
                 "F-rep1": arm["stages"]["F-rep1.stage2"]["S_max"], "A-seq": arm["stages"]["A-seq.stage2"]["S_max"],
                 "F-cons": arm["stages"]["F-cons.stage3"]["S_max"]}
    want = {"F-stage1": 180, "A-stage1": 180, "F-seq": 150, "F-rep4": 300, "F-rep1": 180, "A-seq": 150, "F-cons": 150}
    cmp("ARM_SPACE stages.*.S_max vs Owner message A.2", smax_json, want, "Owner message A.2")
    sbmap = {"F-stage1": sb["F stage 1"], "A-stage1": sb["A stage 1"], "F-seq": sb["F-seq stage 2"],
             "F-rep4": sb["F-replay (4 + 4) stage 2"], "A-seq": sb["A-seq stage 2"]}
    ratios = {}
    for k, s in sbmap.items():
        r = Fr(want[k], s)
        ratios[k] = r
        print(f"    {k:<9} {want[k]:>3} / {s:>3} = {float(r):.4f} (exact {r}); >= 2.3: {r >= Fr(23, 10)}")
    cmp("all ratios >= 2.3", all(r >= Fr(23, 10) for r in ratios.values()), True)
    print(f"    smallest ratio: {min(ratios, key=ratios.get)} {float(min(ratios.values())):.4f}")
    cmp("F-rep1 / F-cons: no SB1 arm (SB1 arms are F-seq, F-replay, A-seq)", sorted(arms), ["A-seq", "F-replay", "F-seq"])
    txt = (f"180 / 78 = {float(ratios['F-stage1']):.2f},180 / 60 = {float(ratios['A-stage1']):.2f},150 / 54 = "
           f"{float(ratios['F-seq']):.2f},300 / 126 = {float(ratios['F-rep4']):.2f},150 / 42 = {float(ratios['A-seq']):.2f}")
    cmp("section S last paragraph: the five ratios (2 d.p.)", txt in sS, True)
    cmp("section S table row stage 1: 2.31 / 3.00", f"F 为 SB1 步数的 {float(ratios['F-stage1']):.2f} 倍,A 为 {float(ratios['A-stage1']):.2f} 倍" in sS, True)
    cmp("section S table row stage 2: 2.78 / 2.38 / 3.57",
        f"F-seq 150(SB1 步数的 {float(ratios['F-seq']):.2f} 倍)、F-rep4 300({float(ratios['F-rep4']):.2f} 倍)、A-seq 150"
        f"({float(ratios['A-seq']):.2f} 倍);F-rep1 180、F-cons 的阶段 3 150(SB1 没有对应的臂)" in sS, True)
    cmp("section S: SB1 steps 78 / 60、54、126、42", "SB1 的对应步数为 78 / 60(F / A 的阶段 1)、54(F-seq)、126(F-rep4,即每批 4 + 4 的复习)、42(A-seq)"
        in sS, True)
    for k, rx in (("F-stage1", r"\(F 的阶段 1,共用\).*?S_max = (\d+)"), ("F-seq", r"\| F-seq \|.*?S_max = (\d+)"),
                  ("F-rep4", r"\| F-rep4 \|.*?S_max = (\d+)"), ("F-rep1", r"\| F-rep1 \|.*?S_max = (\d+)"),
                  ("F-cons", r"\| F-cons\(先学后巩固\) \|.*?S_max = (\d+)")):
        m = re.search(rx, s52)
        cmp(f"protocol 5.2 table S_max {k}", int(m.group(1)) if m else None, want[k])
    m = re.search(r"\| A-seq \| A;只用批 1;到 Acq1 ≥ 0\.80 即停,S_max = (\d+);保存 checkpoint \| A;只用批 2;到 Acq2 ≥ 0\.80 即停,S_max = (\d+) \|", s52)
    cmp("protocol 5.2 table S_max A-seq (stage 1, stage 2)", tuple(int(x) for x in m.groups()) if m else None, (180, 150))
    for k in sbmap:
        m = re.search(rf"^  {re.escape(k)}\s+S_max (\d+)\s+SB1\s+(\d+)\s+ratio ([\d.]+)$", est, re.M)
        cmp(f"Executor stdout S_max line {k}", m.groups() if m else None, (str(want[k]), str(sbmap[k]), f"{float(ratios[k]):.3f}"), "mine")
    for k in ("F-rep1", "F-cons"):
        m = re.search(rf"^  {re.escape(k)}\s+S_max (\d+)\s+\((.*?)\)$", est, re.M)
        cmp(f"Executor stdout S_max line {k} (no SB1 run)", (m.group(1), "no SB1 run" in m.group(2)) if m else None, (str(want[k]), True), "mine")

    # ------------------------------------------------------------------ C3 section S reason (revision item 1)
    print("\n== C3. section S reason: SB1 F-seq stage 2 Acq2 at steps 24, 36, 42, 48, 54")
    f2 = ck("F-seq", 2)
    for q in (12, 24, 36, 42, 48, 54):
        print(f"    step {q:>2}: Acq2 {f2[q][1]} = {float(f2[q][1]):.4f}")
    cmp("Acq2 step 24 -> 36 (exact)", (f2[24][1], f2[36][1]), (Fr(9, 80), Fr(17, 30)))
    cmp("Acq2 step 24 -> 36 (2 d.p.: 0.11 -> 0.57)", (f"{float(f2[24][1]):.2f}", f"{float(f2[36][1]):.2f}"), ("0.11", "0.57"))
    rises = [f2[b][1] - f2[a][1] for a, b in ((36, 42), (42, 48), (48, 54))]
    print("    rises 36 -> 42 -> 48 -> 54:", [f"{r} = {float(r):.4f}" for r in rises])
    cmp("rises (3 d.p.): +0.083, +0.092, +0.096", [f"+{float(r):.3f}" for r in rises], ["+0.083", "+0.092", "+0.096"])
    cmp("section S: 9/80 → 17/30 and the three rises",
        "在 12 步内 Acq2 由 0.11 升到 0.57(第 24 → 36 步,9/80 → 17/30),随后每 6 步上升约 0.09 至 0.10(第 36 → 42 → 48 → 54 步:+0.083、+0.092、+0.096)" in sS, True)
    print(f"    (info) the Owner message's wording \"约 0.09 至 0.10\" is quoted as written; the first rise is {float(rises[0]):.4f}"
          f" ({rises[0]}), i.e. about 0.08; the three exact rises are listed next to it")
    cmp("section S (unchanged paragraph): +0.454 for 24 -> 36", f"+{float(f2[36][1] - f2[24][1]):.3f}", "+0.454")
    a2 = ck("A-seq", 2)
    cmp("section S table check row: A-seq stage 2 24 -> 36: 0.22 -> 0.73",
        (f"{float(a2[24][1]):.2f}", f"{float(a2[36][1]):.2f}", "a 在 12 步之内可从 0.22 升到 0.73(A-seq 阶段 2 第 24 → 36 步)" in sS),
        ("0.22", "0.73", True))
    s1 = ck("F-seq", 1)
    cmp("SB1 F-seq stage-2 end Acq1 (step 54) 29/48 (used for F-cons in section 13 draft; still in ARM_SPACE a0 text)",
        f2[54][0], Fr(29, 48))
    cmp("SB1 stage-1 coarse checks: F 12, 24, 36 -> Acq1 3/10, 3/8, 1/2", [s1[q][0] for q in (12, 24, 36)], [Fr(3, 10), Fr(3, 8), Fr(1, 2)])

    # ------------------------------------------------------------------ C4 tolerances
    print("\n== C4. overshoot tolerances")
    t1, t23 = Fr(1, 20), Fr(1, 10)
    cmp("stage 1: 0.80 + 0.05 = 204/240", (Fr(4, 5) + t1, Fr(204, 240)), (Fr(17, 20), Fr(17, 20)))
    cmp("stages 2, 3: 0.80 + 0.10 = 216/240 = 0.90", (Fr(4, 5) + t23, Fr(216, 240), float(Fr(216, 240))), (Fr(9, 10), Fr(9, 10), 0.9))
    cmp("ARM_SPACE acquisition_check.overshoot_tolerance", arm["acquisition_check"]["overshoot_tolerance"],
        {"stage1": "1/20", "stage2": "1/10", "stage3": "1/10"})
    cmp("ARM_SPACE acquisition_check.coarse_interval_steps / fine_interval_steps",
        (arm["acquisition_check"]["coarse_interval_steps"], arm["acquisition_check"]["fine_interval_steps"]),
        ({"stage1": 12, "stage2": None, "stage3": None}, 3))
    cmp("ARM_SPACE acquisition_check.rule cites 204/240 and 216/240",
        ("a > 204/240" in arm["acquisition_check"]["rule"], "a > 216/240" in arm["acquisition_check"]["rule"]), (True, True))
    cmp("protocol 6.3 item 3: 204/240 (stage 1) and 216/240 (stages 2, 3)",
        ("阶段 1 为 τ_OS = 0.05(a_{s\\*} − 0.80 > 0.05,即 a_{s\\*} > 204/240)" in s63,
         "阶段 2 与阶段 3 为 τ_OS = 0.10(a_{s\\*} − 0.80 > 0.10,即 a_{s\\*} > 216/240" in s63), (True, True))
    # how the SB1 sequences would read under the revised tolerances (report only; SB1 has 6-step checks in stage 2)
    print("    (info) SB1 first check with a >= 0.80 and its excess over 0.80 (SB1's own 12 / 6 schedule):")
    for a, st, ti in (("F-seq", 1, 0), ("A-seq", 1, 0), ("F-seq", 2, 1), ("F-replay", 2, 1), ("A-seq", 2, 1)):
        c = ck(a, st)
        q = min(s for s in c if c[s][ti] >= Fr(4, 5))
        tol = t1 if st == 1 else t23
        print(f"      {a:<8} stage {st}: step {q}, a = {c[q][ti]} = {float(c[q][ti]):.4f}, excess {float(c[q][ti] - Fr(4, 5)):.4f}"
              f" <= {float(tol)}: {c[q][ti] - Fr(4, 5) <= tol}")

    print("\nITEM C RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + "; ".join(FAILS))


if __name__ == "__main__":
    main()
