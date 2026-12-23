# data-auditor round 2 (METRIX-E1-V1B draft, staged tree 2ceb37be), item E.
# Written by the data-auditor for this round; no Executor code is imported, called or copied (Executor's
# v1_curves_selfcheck.py is not read or run). Reads no TEST data, loads no tokenizer and no model.
#
#  E1. section V of the draft and the "自查" rows 1 and 2: round-1 tree 15a3ed20 vs ef10465 vs the staged index.
#  E2. fresh recomputation from the committed v1 curves metrix/e1-v1/results/runs/{F,L,A}-seed{101,202,303}.json:
#      per dose point, every DEV-QA learned question judged from its 4 candidate scores (strict argmax, ties wrong),
#      Score per fact = correct / questions (Fraction), Acq = mean over the 240 learned facts; compared with the
#      record's acq and summary.acq; then the rises between adjacent dose points, rise x 3 / step gap, the drops,
#      and the first pass with Acq >= 0.70 / 0.80 / 0.90.
#  E3. the fresh values vs the values printed in my round-1 stdout (audit/da_r1_curves_stdout.txt).
#  E4. the draft wording of section V items 1-2 and the "自查" rows 1-2, rebuilt from the fresh values, searched in
#      the staged draft.
import json
import re
import subprocess
import sys
from decimal import Decimal, ROUND_HALF_UP, getcontext
from fractions import Fraction

REPO = "/home/user/OpenMythos"
TREE_R1 = "15a3ed20a498a3a086315547a836dc5bff70beb2"
DRAFT_COMMIT = "ef10465b9631c6b650c88dd80c8bf96828373578"
DP = "metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md"
R1_STDOUT = "metrix/e1-v1b/audit/da_r1_curves_stdout.txt"
getcontext().prec = 50
problems = []


def blob(spec):
    return subprocess.run(["git", "-C", REPO, "cat-file", "blob", spec], capture_output=True, check=True).stdout.decode("utf-8")


def r(x, n=4):
    """Fraction -> decimal string, n places, half up."""
    d = Decimal(x.numerator) / Decimal(x.denominator)
    return str(d.quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP))


def check(ok, msg):
    print("   %s  %s" % ("OK  " if ok else "FAIL", msg))
    if not ok:
        problems.append(msg)


def section_v(text):
    a = text.index("## V. ")
    b = text.index("## 0. ", a)
    return text[a:b]


print("# data-auditor round 2, item E: section V items 1-2 and the self-check rows 1-2 after the revision")
d_r1 = blob("%s:%s" % (TREE_R1, DP))
d_head = blob("%s:%s" % (DRAFT_COMMIT, DP))
d_idx = blob(":" + DP)
print("\n## E1. section V text: round-1 tree / ef10465 / index")
v_r1, v_head, v_idx = section_v(d_r1), section_v(d_head), section_v(d_idx)
print("   section V chars: r1 tree %d, ef10465 %d, index %d" % (len(v_r1), len(v_head), len(v_idx)))
check(d_r1 == d_head, "draft in round-1 tree 15a3ed20 == draft in ef10465 (whole file)")
check(v_r1 == v_idx, "section V (from '## V. ' to '## 0. ') identical in the round-1 tree and the staged index")
rows = {}
for tag, t in (("r1", d_r1), ("idx", d_idx)):
    for k in ("1", "2"):
        m = re.search(r"^\| %s\. [^\n]*$" % k, t[t.index("**自查"):], re.M)
        rows[(tag, k)] = m.group(0) if m else None
for k in ("1", "2"):
    check(rows[("r1", k)] is not None and rows[("r1", k)] == rows[("idx", k)], "self-check row %s identical (r1 tree vs index)" % k)
    print("      row %s: %s" % (k, rows[("idx", k)]))

print("\n## E2. fresh recomputation from the v1 curves")
curves = {}
acq_mismatch = []
for meth in "FLA":
    for seed in (101, 202, 303):
        run = "%s-seed%d" % (meth, seed)
        d = json.loads(blob("HEAD:metrix/e1-v1/results/runs/%s.json" % run))
        pts = []
        for dp in d["dose_points"]:
            per_fact = {}
            for q in dp["units"]["qa"]:
                fid = q["fact_id"]
                if not fid.startswith("E1V1-L-"):
                    continue
                s = q["scores"]
                a = q["answer_index"]
                ok = all(s[a] > s[j] for j in range(len(s)) if j != a)
                c, n = per_fact.get(fid, (0, 0))
                per_fact[fid] = (c + (1 if ok else 0), n + 1)
            assert len(per_fact) == 240, (run, dp["pass"], len(per_fact))
            acq = sum(Fraction(c, n) for c, n in per_fact.values()) / 240
            rec = Fraction(dp["acq"])
            rec2 = Fraction(dp["summary"]["acq"])
            if not (acq == rec == rec2):
                acq_mismatch.append("%s pass %s: recomputed %s, acq %s, summary.acq %s" % (run, dp["pass"], acq, rec, rec2))
            pts.append((dp["pass"], dp["step"], acq))
        curves[(meth, seed)] = pts
        print("   %s passes %s Acq %s" % (run, [p for p, _, _ in pts], [str(x) for _, _, x in pts]))
n_pts = sum(len(v) for v in curves.values())
for x in acq_mismatch:
    print("   MISMATCH " + x)
check(n_pts == 90 and not acq_mismatch, "90 dose points; recomputed Acq == acq == summary.acq at every point (mismatches %d)" % len(acq_mismatch))

rises = {m: [] for m in "FLA"}
for (meth, seed), pts in curves.items():
    for (p0, s0, a0), (p1, s1, a1) in zip(pts, pts[1:]):
        rise = a1 - a0
        rises[meth].append((rise, rise * 3 / (s1 - s0), seed, p0, p1, s1 - s0))
fresh = {}
for m in "FLA":
    iv = rises[m]
    mr = max(x[0] for x in iv)
    mp = max(x[1] for x in iv)
    drops = [x for x in iv if x[0] < 0]
    fresh[m] = {
        "intervals": len(iv),
        "max_rise": [x for x in iv if x[0] == mr],
        "max_per3": [x for x in iv if x[1] == mp],
        "drops": len(drops),
        "max_drop": min(x[0] for x in drops),
        "min_gap": min(x[5] for x in iv),
    }
    for x in fresh[m]["max_rise"]:
        print("   %s MAX RISE %s (%s) seed %d pass %d->%d gap %d; per3 %s (%s)" % (m, r(x[0]), x[0], x[2], x[3], x[4], x[5], r(x[1]), x[1]))
    for x in fresh[m]["max_per3"]:
        print("   %s MAX PER3 %s (%s) seed %d pass %d->%d gap %d; rise %s" % (m, r(x[1]), x[1], x[2], x[3], x[4], x[5], r(x[0])))
    print("   %s DROPS %d of %d; largest drop %s (%s)" % (m, fresh[m]["drops"], fresh[m]["intervals"], r(fresh[m]["max_drop"]), fresh[m]["max_drop"]))
overall = max(fresh[m]["max_per3"][0][1] for m in "FLA")
overall_m = [m for m in "FLA" if fresh[m]["max_per3"][0][1] == overall]
margin = Fraction(5, 100) - overall
ratio = Fraction(5, 100) / overall
min_gap = min(fresh[m]["min_gap"] for m in "FLA")
print("   OVERALL max per3 %s (%s) method %s; 0.05 - max = %s (%s); 0.05 / max = %s; smallest gap %d"
      % (r(overall), overall, overall_m, r(margin), margin, r(ratio, 2), min_gap))
first = {}
for t in ("0.70", "0.80", "0.90"):
    for (meth, seed), pts in curves.items():
        hit = [p for p, _, a in pts if a >= Fraction(t)]
        first[(meth, seed, t)] = hit[0] if hit else None
for m in "FLA":
    print("   %s first pass with Acq >= 0.90: %s; >= 0.80: %s; >= 0.70: %s" % (
        m, {s: first[(m, s, "0.90")] for s in (101, 202, 303)}, {s: first[(m, s, "0.80")] for s in (101, 202, 303)},
        {s: first[(m, s, "0.70")] for s in (101, 202, 303)}))
a_not16 = [s for s in (101, 202, 303) if first[("A", s, "0.90")] is None or first[("A", s, "0.90")] > 16]
print("   A seeds not reaching 0.90 within 16 passes: %s" % a_not16)

print("\n## E3. fresh values vs my round-1 stdout (%s)" % R1_STDOUT)
r1 = blob("HEAD:" + R1_STDOUT)
r1_wt = open(REPO + "/" + R1_STDOUT, encoding="utf-8").read()
print("   round-1 stdout: committed blob == working tree: %s" % (r1 == r1_wt))
cmp_n = 0
for m in "FLA":
    got = re.findall(r"^\s+%s MAX RISE \S+ \((\S+)\) seed (\d+) pass (\d+)->(\d+) gap (\d+) steps; per3 of that interval \S+ \((\S+)\)$" % m, r1, re.M)
    mine = [(str(x[0]), str(x[2]), str(x[3]), str(x[4]), str(x[5]), str(x[1])) for x in fresh[m]["max_rise"]]
    check(sorted(got) == sorted(mine), "%s MAX RISE lines: r1 %s == fresh %s" % (m, got, mine)); cmp_n += 1
    got = re.findall(r"^\s+%s MAX PER3 \S+ \((\S+)\) seed (\d+) pass (\d+)->(\d+) gap (\d+) steps" % m, r1, re.M)
    mine = [(str(x[1]), str(x[2]), str(x[3]), str(x[4]), str(x[5])) for x in fresh[m]["max_per3"]]
    check(sorted(got) == sorted(mine), "%s MAX PER3 lines: r1 %s == fresh %s" % (m, got, mine)); cmp_n += 1
    g = re.search(r"^\s+%s DROPS: (\d+) of (\d+) intervals; largest drop \S+ \((\S+)\)" % m, r1, re.M)
    mine = (str(fresh[m]["drops"]), str(fresh[m]["intervals"]), str(fresh[m]["max_drop"]))
    check(g is not None and g.groups() == mine, "%s DROPS: r1 %s == fresh %s" % (m, g.groups() if g else None, mine)); cmp_n += 1
g = re.search(r"^OVERALL max per3 over F, L, A: \S+ \((\S+)\) method (\w)", r1, re.M)
check(g is not None and g.groups() == (str(overall), overall_m[0]), "OVERALL max per3: r1 %s == fresh %s" % (g.groups() if g else None, (str(overall), overall_m[0]))); cmp_n += 1
g = re.search(r"^OVERALL 0.05 - max per3 = \S+ \((\S+)\)", r1, re.M)
check(g is not None and g.group(1) == str(margin), "margin: r1 %s == fresh %s" % (g.group(1) if g else None, margin)); cmp_n += 1
for m in "FLA":
    g = re.search(r"^%s first pass with Acq >= 0.90: (\{[^}]*\})" % m, r1, re.M)
    mine = str({s: first[(m, s, "0.90")] for s in (101, 202, 303)})
    check(g is not None and g.group(1) == mine, "%s first pass >= 0.90: r1 %s == fresh %s" % (m, g.group(1) if g else None, mine)); cmp_n += 1
for (meth, seed, t), p in sorted(first.items()):
    g = re.search(r"^%s-seed%d: (t=0\.70: .*)$" % (meth, seed), r1, re.M)
    seg = re.search(r"t=%s: (pass (\d+)|none in 32 passes)" % t, g.group(1)) if g else None
    r1p = (int(seg.group(2)) if seg and seg.group(2) else None) if seg else "absent"
    if r1p != p:
        problems.append("first pass %s-seed%d t=%s: r1 %s fresh %s" % (meth, seed, t, r1p, p))
    cmp_n += 1
print("   first-pass values (27 = 9 runs x 3 t) compared with the round-1 per-run lines; differences: %d"
      % len([x for x in problems if x.startswith("first pass")]))
print("   comparisons with round 1: %d" % cmp_n)

print("\n## E4. draft wording rebuilt from the fresh values, searched in the staged draft (section V)")
F, L, A = fresh["F"], fresh["L"], fresh["A"]
fr, lr_, ar = F["max_rise"][0], L["max_rise"][0], A["max_rise"][0]
lp = L["max_per3"][0]
claims = [
    ("V.1 F max rise", "F %s(%s;种子 %d,第 %d→%d 遍,%d 步,折合每 3 步 %s)" % (r(fr[0]), fr[0], fr[2], fr[3], fr[4], fr[5], r(fr[1]))),
    ("V.1 A max rise", "A %s(%s;种子 %d,第 %d→%d 遍,%d 步,每 3 步 %s)" % (r(ar[0]), ar[0], ar[2], ar[3], ar[4], ar[5], r(ar[1]))),
    ("V.1 L max rise and L max per3", "L %s(%s;种子 %d,第 %d→%d 遍,%d 步,每 3 步 %s;L 每 3 步的平均上升量最大为 %s,种子 %d,第 %d→%d 遍,%d 步)"
     % (r(lr_[0]), lr_[0], lr_[2], lr_[3], lr_[4], lr_[5], r(lr_[1]), r(lp[1]), lp[2], lp[3], lp[4], lp[5])),
    ("V.1 fastest rate", "按 v1 最快的平均速率(%s / 3 步)" % r(overall)),
    ("V.1 margin and ratio", "余量 %s(0.05 是该速率的 %s 倍)" % (r(margin), r(ratio, 2))),
    ("V.1 smallest gap", "v1 的剂量点最少相隔 %d 步" % min_gap),
    ("V.1 drops", "F 的 %d 个区间中 %d 个下降,最大降幅 %s;L %d 个,%s;A %d 个,%s" % (
        F["intervals"], F["drops"], r(-F["max_drop"]), L["drops"], r(-L["max_drop"]), A["drops"], r(-A["max_drop"]))),
    ("V.2 F first passes", "F 三个种子为 %s" % "、".join(str(first[("F", s, "0.90")]) for s in (101, 202, 303))),
    ("V.2 A first passes", "A 三个种子为 %s" % "、".join(str(first[("A", s, "0.90")]) for s in (101, 202, 303))),
    ("V.2 A seed outside 16 passes", "种子 %s 在 16 遍内没有达到" % "、".join(str(s) for s in a_not16)),
    ("V.2 L none within 32 passes", "L(学习率 1e-3)三个种子在 32 遍内都没有达到" if all(first[("L", s, "0.90")] is None for s in (101, 202, 303)) else "<L reached>"),
    ("V.2 A may be NOT_REACHED", "A 在 t = 0.90 可能为 NOT_REACHED(种子 %s)" % "、".join(str(s) for s in a_not16)),
    ("self-check row 1", "F:%s(%s),%d 步,%s;L:%s(%s),%d 步,%s(L 每 3 步平均上升量的最大值 %s,在 %d 步的区间上);A:%s(%s),%d 步,%s。三种方法每 3 步平均上升量的最大值 %s(%s),超调容差 0.05 的余量 %s(%s 倍)"
     % (r(fr[0]), fr[0], fr[5], r(fr[1]), r(lr_[0]), lr_[0], lr_[5], r(lr_[1]), r(lp[1]), lp[5], r(ar[0]), ar[0], ar[5], r(ar[1]),
        r(overall), overall_m[0], r(margin), r(ratio, 2))),
    ("self-check row 1 drops", "下降区间 F %d/%d、L %d/%d、A %d/%d" % (F["drops"], F["intervals"], L["drops"], L["intervals"], A["drops"], A["intervals"])),
    ("self-check row 1 gap", "v1 剂量点最少相隔 %d 步" % min_gap),
    ("self-check row 2", "种子 101:%s;种子 202:%s;种子 303:%s。种子 %s 在 16 遍(480 步)内没有达到" % (
        first[("A", 101, "0.90")], first[("A", 202, "0.90")], first[("A", 303, "0.90")], "、".join(str(s) for s in a_not16))),
]
for label, s in claims:
    ok = s in v_idx
    print("   %s %-30s :: %s" % ("OK  " if ok else "FAIL", label, s))
    if not ok:
        problems.append("draft claim not found: " + label)
print("   note: A's maximal rise %s occurs in %d intervals: %s; the draft cites seed %d pass %d->%d (one of them)"
      % (ar[0], len(A["max_rise"]), ["seed %d pass %d->%d" % (x[2], x[3], x[4]) for x in A["max_rise"]], ar[2], ar[3], ar[4]))
print("   claims %d; not found %d" % (len(claims), len([p for p in problems if p.startswith("draft claim")])))

print("\nPROBLEMS: %d" % len(problems))
for p in problems:
    print("   " + p)
print("RESULT: %s" % ("OK" if not problems else "NOT OK"))
sys.exit(0 if not problems else 1)
