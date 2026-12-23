# ib_2: iso brackets and the in-place saving rule (protocol v1 section 6.4 rules 1-3 and 2a, section 6.7), implemented
# by the data-auditor from the protocol text and compared with the Executor's reports/impl/b/cases/iso_cases.json
# (review tree): for every one of the 300 sequences and every t in {0.70, 0.80, 0.90}: status, j*, w (exact); and the
# set of dose points saved in place (6.7). Also: both ends of every qualified bracket are in the saved set.
# Exact rationals throughout (fractions.Fraction; t and tau_DEV as Fraction("0.70") etc., protocol 6.4 2a).
import os
import random
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_lib as L  # noqa: E402

ok = True


def check(cond, what):
    global ok
    L.out(("OK   " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


ds = L.frozen_json("DOSE_SPACE.json")
proto = L.frozen_protocol_text()
TARGETS = [Fraction("0.70"), Fraction("0.80"), Fraction("0.90")]
TAU = Fraction("0.10")
check([Fraction(repr(x)) for x in ds["iso"]["targets"]] == TARGETS, "DOSE_SPACE iso.targets %s = Fraction('0.70'), ('0.80'), ('0.90')" % ds["iso"]["targets"])
check(Fraction(repr(ds["iso"]["tau_dev"])) == TAU, "DOSE_SPACE iso.tau_dev %s = Fraction('0.10')" % ds["iso"]["tau_dev"])
check('`Fraction("0.70")`、`Fraction("0.80")`、`Fraction("0.90")`、`Fraction("0.10")`' in proto, "protocol 6.4 2a names these exact values")
NPTS = ds["dose"]["points"]
check(NPTS == 10 and len(ds["dose"]["ladder_passes"]) == 10, "10 dose points")
LABEL = {t: "%.2f" % float(t) for t in TARGETS}     # '0.70', '0.80', '0.90' as in the purposes of protocol 8


def crossing(a, t, upto):
    """Smallest 1-based j in 2..upto with a_{j-1} < t <= a_j (protocol 6.4 rule 1), else None."""
    for j in range(2, upto + 1):
        if a[j - 2] < t and t <= a[j - 1]:
            return j
    return None


def bracket(a, t):
    j = crossing(a, t, len(a))
    if j is None:
        return {"status": "NOT_REACHED", "j_star": None, "w": None, "why": "rule 1"}
    lo, hi = a[j - 2], a[j - 1]
    if t - lo > TAU or hi - t > TAU:                       # rule 2
        return {"status": "NOT_REACHED", "j_star": j, "w": None, "why": "rule 2"}
    w = (t - lo) / (hi - lo)                                # rule 3
    assert Fraction(0) < w <= Fraction(1)
    assert (1 - w) * lo + w * hi == t
    return {"status": "BRACKETED", "j_star": j, "w": w, "why": None}


def saved(a):
    """Protocol 6.7: after dose point j, save iff some t is not yet crossed before j (no i < j with a_{i-1} < t <= a_i)
    and |a_j - t| <= 0.10."""
    out = []
    for j in range(1, len(a) + 1):
        if any(crossing(a, t, j - 1) is None and abs(a[j - 1] - t) <= TAU for t in TARGETS):
            out.append(j)
    return out


cases = L.case_json("iso_cases.json")
check(len(cases) == 300, "300 sequences in iso_cases.json")
mism = []
n_br = n_nr1 = n_nr2 = 0
ends_missing_mine = ends_missing_exec = 0
boundary = {"a_j* == t": 0, "t - a_lo == tau": 0, "a_hi - t == tau": 0, "a_j-1 == t (no bracket at j)": 0,
            "6.7 |a_j - t| == tau": 0}
nonmono = 0
for k, c in enumerate(cases):
    a = [Fraction(s) for s in c["acq"]]
    if len(a) != NPTS or [str(x) for x in a] != c["acq"]:
        mism.append((k, "acq not 10 canonical fractions"))
        continue
    if any(a[i] > a[i + 1] for i in range(NPTS - 1)):
        nonmono += 1
    for t in TARGETS:
        mine = bracket(a, t)
        ex = c["brackets"][LABEL[t]]
        ex_w = None if ex["w"] is None else Fraction(ex["w"])
        if ex["status"] != mine["status"] or ex["j_star"] != mine["j_star"] or ex_w != mine["w"] or \
                (ex["w"] is not None and ex["w"] != str(mine["w"])):
            mism.append((k, LABEL[t], ex, {x: (str(v) if isinstance(v, Fraction) else v) for x, v in mine.items()}))
        if mine["status"] == "BRACKETED":
            n_br += 1
            j = mine["j_star"]
            if a[j - 1] == t:
                boundary["a_j* == t"] += 1
            if t - a[j - 2] == TAU:
                boundary["t - a_lo == tau"] += 1
            if a[j - 1] - t == TAU:
                boundary["a_hi - t == tau"] += 1
        elif mine["why"] == "rule 1":
            n_nr1 += 1
        else:
            n_nr2 += 1
        if any(a[j - 2] == t for j in range(2, NPTS + 1)):
            boundary["a_j-1 == t (no bracket at j)"] += 1
        if any(abs(x - t) == TAU for x in a):
            boundary["6.7 |a_j - t| == tau"] += 1
    s_mine = saved(a)
    if s_mine != c["saved"]:
        mism.append((k, "saved", c["saved"], s_mine))
    for t in TARGETS:
        b = bracket(a, t)
        if b["status"] == "BRACKETED":
            ends = {b["j_star"] - 1, b["j_star"]}
            ends_missing_mine += not ends <= set(s_mine)
            ends_missing_exec += not ends <= set(c["saved"])

L.out("auditor: %d brackets (BRACKETED), %d NOT_REACHED by rule 1, %d NOT_REACHED by rule 2 (tau_DEV), over 300 x 3" % (n_br, n_nr1, n_nr2))
L.out("non-monotone sequences: %d / 300" % nonmono)
L.out("boundary cases present (count of (sequence, t) pairs):", boundary)
L.out("saved dose points in total (auditor): %d" % sum(len(saved([Fraction(s) for s in c["acq"]])) for c in cases))
check(not mism, "status, j*, w (exact, also as the same string) and the 6.7 saved set equal the Executor's for all 300 sequences (mismatches: %d)" % len(mism))
for m in mism[:20]:
    L.out("  mismatch:", m)
check(n_br == 245, "number of brackets 245 = the Executor's printed count (t2_generate_cases.txt)")
check(ends_missing_mine == 0, "auditor: both ends of every qualified bracket are in the auditor's saved set (missing: %d)" % ends_missing_mine)
check(ends_missing_exec == 0, "Executor: both ends of every qualified bracket are in the Executor's saved set (missing: %d)" % ends_missing_exec)

# Property check of the protocol claim ("任何合格的夹逼两端都满足这个条件") on the auditor's own random sequences,
# including non-monotone ones and exact boundary values (auditor's own seed; not compared with any Executor value).
r = random.Random(20261129 * 7 + 1)
viol = 0
nb = 0
for _ in range(30000):
    den = r.choice([240, 40, 20, 10, 2])
    kind = r.randrange(3)
    if kind == 0:
        v = sorted(r.randint(0, den) for _ in range(NPTS))
    elif kind == 1:
        v = [r.randint(0, den) for _ in range(NPTS)]
    else:
        v = [min(den, max(0, x + r.randint(-den // 5, den // 5))) for x in sorted(r.randint(0, den) for _ in range(NPTS))]
    a = [Fraction(x, den) for x in v]
    s = set(saved(a))
    for t in TARGETS:
        b = bracket(a, t)
        if b["status"] == "BRACKETED":
            nb += 1
            viol += not {b["j_star"] - 1, b["j_star"]} <= s
check(viol == 0, "auditor property check, 30,000 own random sequences: %d brackets, %d with an end not saved" % (nb, viol))

L.out("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
