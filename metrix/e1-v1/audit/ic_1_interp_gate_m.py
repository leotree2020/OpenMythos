# ic_1 (item 1): the interpretation statuses after the ruling on stage B, and V1-I25 against gate.gate_m.
# (a) interpretations.py of the review tree read with `ast` (the git blob, not imported): ids V1-I1..V1-I25 in order,
#     every status the ruling's text 「ACCEPTED（Review Gate 2026-11-29）」 (taken from IMPL_C_OWNER_MESSAGE.md, item 1),
#     no PENDING; V1-I25's text. Then the imported module (object under test): pending() == [], pending_problem() None.
# (b) gate.gate_m (object under test) driven with the auditor's own inputs: acquisition curves -> the auditor's own
#     6.4 brackets (exact fractions), per-unit damages from the auditor's own generator, D1 domains, margins, D2
#     QUALIFIED, the TEST match all MATCHED. Expectation (protocol 8, 9.3, 9.4 line "多重比较"; V1-I25): the primary
#     family = TEST, t 0.80, D1-diff, L-F and A-F: every per-seed CI and the seed-average CI at percentiles 1.25 / 98.75;
#     every other comparison and every per-method damage (X-N), per seed and seed-average, at 2.5 / 97.5; DEV all
#     2.5 / 97.5. The auditor recomputes every bootstrap (rng_rule(BOOTSTRAP_SEED, purpose), purposes of protocol 8,
#     D1 within domains in the order books, c4, fineweb, wikitext; D2 unstratified; B11 percentiles; B = the frozen
#     replicates) and compares point, ci_low, ci_high (|diff| <= 1e-12) and the reported ci_percentiles; a control
#     shows that the other percentile pair gives a different interval (the check discriminates).
import ast
import math
import os
import random
import re
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_lib as L  # noqa: E402

os.environ["GIT_OPTIONAL_LOCKS"] = "0"
c = L.Checker()

L.out("== (a) interpretations.py of the review tree (ast)")
owner = open(os.path.join(L.V1, "tasks", "IMPL_C_OWNER_MESSAGE.md"), encoding="utf-8").read()
m = re.search(r"1\. V1-I7 至 V1-I24 全部接受。在阶段 C 的第一个工作提交中把它们的 status 设为「([^」]+)」", owner)
ruling_status = m.group(1) if m else None
L.out("ruling item 1 status text: %r" % ruling_status)
c(ruling_status == L.ACCEPTED, "the ruling's status text is %r" % L.ACCEPTED)
c("4. IB-37:主比较中每个种子的 CI 也用 97.5%。接受,登记为新的解释并设为 ACCEPTED。" in owner.replace("：", ":").replace("，", ",")
  or "IB-37：主比较中每个种子的 CI 也用 97.5%。接受，登记为新的解释并设为 ACCEPTED。" in owner,
  "ruling item 4: IB-37 (per-seed CI 97.5% in the primary family) registered and ACCEPTED")
src = L.blob(L.TREE, L.P + "src/metrix_e1v1/interpretations.py").decode("utf-8")
tree = ast.parse(src)
consts = {}
for n in tree.body:
    if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and \
            isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
        consts[n.targets[0].id] = n.value.value
ents = [n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ENTRIES"][0].value.elts
rows = []
for d in ents:
    kv = {k.value: v for k, v in zip(d.keys, d.values)}
    st = kv["status"]
    status = st.value if isinstance(st, ast.Constant) else consts.get(st.id) if isinstance(st, ast.Name) else None
    rows.append({"id": ast.literal_eval(kv["id"]), "status": status, "status_expr": ast.unparse(st),
                 "stage": ast.literal_eval(kv["stage"]), "text": ast.literal_eval(kv["text"])})
for r in rows:
    L.out("  %-6s stage %s status %-11s = %r" % (r["id"], r["stage"], r["status_expr"], r["status"]))
c([r["id"] for r in rows] == ["V1-I%d" % i for i in range(1, 26)], "ids are V1-I1 .. V1-I25 in order (25 entries)")
c(all(r["status"] == L.ACCEPTED for r in rows), "every status is exactly %r" % L.ACCEPTED)
c(consts.get("PENDING") == "PENDING_REVIEW_GATE" and not any(r["status_expr"] == "PENDING" or r["status"] == consts["PENDING"]
                                                             for r in rows), "no entry is PENDING")
v25 = rows[24]["text"]
L.out("  V1-I25 text: " + v25)
for needle in ("primary family (TEST, t = 0.80, D1-diff; Delta(L-F) and Delta(A-F))",
               "per-seed bootstrap CIs are 97.5% CIs (percentiles 1.25 and 98.75) like the seed-average CI",
               "every other comparison uses 95% CIs for both"):
    c(needle in v25, "V1-I25 says %r" % needle)

sys.path.insert(0, L.SRC_DIR)
from metrix_e1v1 import interpretations as INT  # noqa: E402  (object under test)
c(INT.pending() == [] and INT.pending_problem() is None, "imported module: pending() == [] and pending_problem() is None")
c(len(INT.ENTRIES) == 25 and all(e["status"] == L.ACCEPTED for e in INT.ENTRIES), "imported module: 25 entries, all ACCEPTED")

L.out("== (b) gate.gate_m driven with the auditor's inputs")
from metrix_e1v1 import contract as C  # noqa: E402  (object under test)
from metrix_e1v1 import frozen as FZ  # noqa: E402
from metrix_e1v1 import gate as G  # noqa: E402

ds, dmg = L.frozen_json("DOSE_SPACE.json"), L.frozen_json("DAMAGE_MANIFEST.json")
proto = L.frozen_protocol_text()
SEEDS = ds["seeds"]["training_seeds"]
N_DOSE = len(ds["dose"]["ladder_passes"])
T_LAB = ["%.2f" % t for t in ds["iso"]["targets"]]
TAU = Fraction(str(ds["iso"]["tau_dev"]))
B = dmg["statistics"]["replicates"]
BS = int(re.fullmatch(r"BOOTSTRAP_SEED = (\d+)", dmg["statistics"]["seed"]).group(1))
DOMS = dmg["d1"]["domains"]
SAME, DIFF = dmg["d1"]["anchor_source_groups"]["same"], dmg["d1"]["anchor_source_groups"]["different"]
MDOMS = {"D1-all": DOMS, "D1-diff": [d for d in DOMS if d in DIFF], "D1-same": [d for d in DOMS if d in SAME],
         "D1-books": ["books"], "D1-c4": ["c4"], "D1-wikitext": ["wikitext"]}
METRICS = ["D1-all", "D1-diff", "D1-same", "D2", "D1-books", "D1-c4", "D1-wikitext"]      # protocol 9.3
c("`BOOTSTRAP_SEED = %d`" % BS in proto and "各用 97.5% CI(第 1.25 与 98.75 百分位)" in proto and
  "95% CI 为第 2.5 与 97.5 百分位" in proto and "每个方法自身的损伤),报告 95% CI" in proto and
  "`<X>-<Y>:<split>:<指标>:<t>:<seed 或 avg>`" in proto,
  "protocol: BOOTSTRAP_SEED %d; primary 97.5%% (1.25 / 98.75); 95%% = 2.5 / 97.5 (also each method's own damage); "
  "purpose <X>-<Y>:<split>:<metric>:<t>:<seed or avg>" % BS)
L.out("frozen: seeds %s, %d dose points, t %s, tau_DEV %s, B %d, domains %s (same %s)" % (SEEDS, N_DOSE, T_LAB, TAU, B,
                                                                                       DOMS, SAME))
real_fz = FZ.load()
contract = C.load(real_fz)
c(list(contract.training_seeds) == SEEDS and contract.statistics.n_boot == B and contract.statistics.bootstrap_seed == BS,
  "the contract (object) has the frozen seeds, B and BOOTSTRAP_SEED (inputs agree)")

# -- the auditor's inputs
rng = random.Random(20261129)
CURVES = {}
for mi, x in enumerate(("F", "L", "A")):
    for si, s in enumerate(SEEDS):
        off = Fraction(mi * 3 + si, 200)          # 0 .. 0.04, keeps every t bracketed within tau_DEV
        base = ["0.05", "0.20", "0.40", "0.60", "0.66", "0.74", "0.79", "0.86", "0.93", "0.97"]
        CURVES[(x, s)] = [min(Fraction(v) + off, Fraction(1)) for v in base][:N_DOSE]


def bracket(a, t):
    for j in range(2, len(a) + 1):
        lo, hi = a[j - 2], a[j - 1]
        if lo < t <= hi:
            if t - lo > TAU or hi - t > TAU:
                return None
            return {"status": "BRACKETED", "t": t, "j_star": j, "lo": j - 1, "hi": j, "a_lo": lo, "a_hi": hi,
                    "w": (t - lo) / (hi - lo), "reason": None}
    return None


points = {}
for x in ("F", "L", "A"):
    points[x] = {}
    for lab in T_LAB:
        bs = {s: bracket(CURVES[(x, s)], Fraction(lab)) for s in SEEDS}
        assert all(bs.values()), (x, lab)
        points[x][lab] = {"status": "COMPARABLE", "seeds": bs}
DOMS_OF = [DOMS[i % len(DOMS)] for i in range(12)]               # 3 windows per domain, interleaved
N_ITEMS = 7
units = {x: {s: {j: {"d": [rng.uniform(-0.2, 0.6) for _ in DOMS_OF], "e": [rng.uniform(-0.3, 0.3) for _ in range(N_ITEMS)]}
                 for j in range(1, N_DOSE + 1)} for s in SEEDS} for x in ("F", "L", "A")}
margins = {"D1-all": 0.02, "D1-diff": 0.02, "D1-same": 0.02, "D2": 0.03}
match = {(x, lab): {"acq_test": Fraction(lab), "status": None if x == "F" else "MATCHED"}
         for x in ("F", "L", "A") for lab in T_LAB}
L.out("inputs: brackets e.g. F seed 101: %s" % {lab: (points["F"][lab]["seeds"][101]["lo"], points["F"][lab]["seeds"][101]["hi"],
                                                     str(points["F"][lab]["seeds"][101]["w"])) for lab in T_LAB})
L.out("inputs: %d D1 windows %s, %d D2 items, margins %s, D2 QUALIFIED, TEST match all MATCHED" % (
    len(DOMS_OF), {d: DOMS_OF.count(d) for d in DOMS}, N_ITEMS, margins))


def interp(x, s, lab, kind):
    b = points[x][lab]["seeds"][s]
    w0, w1 = float(1 - b["w"]), float(b["w"])
    return [w0 * p + w1 * q for p, q in zip(units[x][s][b["lo"]][kind], units[x][s][b["hi"]][kind])]


def avg3(rows):
    return [sum(col) / len(rows) for col in zip(*rows)]


def boot(values, metric, purpose, pcts):
    r = L.rng_rule(BS, purpose)
    if metric == "D2":
        n = len(values)
        point = math.fsum(values) / n
        reps = [math.fsum(r.choices(values, k=n)) / n for _ in range(B)]
    else:
        groups = [[v for v, d in zip(values, DOMS_OF) if d == dom] for dom in MDOMS[metric]]
        point = math.fsum(math.fsum(g) / len(g) for g in groups) / len(groups)
        reps = [math.fsum(math.fsum(r.choices(g, k=len(g))) / len(g) for g in groups) / len(groups) for _ in range(B)]
    s = sorted(reps)
    return {"point": point, "lo": L.percentile_b11(s, pcts[0]), "hi": L.percentile_b11(s, pcts[1]), "sorted": s}


PRIMARY = {"L-F:TEST:D1-diff:0.80", "A-F:TEST:D1-diff:0.80"}
TOL = 1e-12
for split in ("TEST", "DEV"):
    res = G.gate_m(split, points, units, DOMS_OF, contract, margins, "QUALIFIED", match=match if split == "TEST" else None)
    comps, dmgs = res["comparisons"], res["damage"]
    want_c = {"%s-F:%s:%s:%s" % (x, split, mt, lab) for x in ("L", "A") for mt in METRICS for lab in T_LAB}
    want_d = {"%s-N:%s:%s:%s" % (x, split, mt, lab) for x in ("F", "L", "A") for mt in METRICS for lab in T_LAB}
    c(set(comps) == want_c and set(dmgs) == want_d, "%s: %d comparisons and %d damages, the keys of protocol 9.3" % (
        split, len(want_c), len(want_d)))
    n_cmp = n_bad = n_lab = 0
    by_pct = {}
    controls = []
    for key in sorted(want_c | want_d):
        x, y = key.split(":")[0].split("-")
        mt, lab = key.split(":")[2], key.split(":")[3]
        kind = "e" if mt == "D2" else "d"
        exp_p = [1.25, 98.75] if key in PRIMARY else [2.5, 97.5]
        got = comps[key] if y == "F" else dmgs[key]
        if y == "F":
            n_lab += 1
            if got.get("ci_percentiles") != exp_p:
                n_bad += 1
                L.out("  MISMATCH %s ci_percentiles %r, expected %r" % (key, got.get("ci_percentiles"), exp_p))
        vx = {s: interp(x, s, lab, kind) for s in SEEDS}
        if y == "F":
            vy = {s: interp("F", s, lab, kind) for s in SEEDS}
            vals = {str(s): [a - b for a, b in zip(vx[s], vy[s])] for s in SEEDS}
            vals["avg"] = [a - b for a, b in zip(avg3([vx[s] for s in SEEDS]), avg3([vy[s] for s in SEEDS]))]
        else:
            vals = {str(s): vx[s] for s in SEEDS}
            vals["avg"] = avg3([vx[s] for s in SEEDS])
        for sk, v in vals.items():
            purpose = "%s-%s:%s:%s:%s:%s" % (x, y, split, mt, lab, sk)
            mine = boot(v, mt, purpose, exp_p)
            g = got[sk]
            n_cmp += 1
            ok = (g.get("purpose", purpose) == purpose and g.get("ci_percentiles") == exp_p and
                  abs(g["point"] - mine["point"]) <= TOL and abs(g["ci_low"] - mine["lo"]) <= TOL and
                  abs(g["ci_high"] - mine["hi"]) <= TOL)
            by_pct.setdefault(tuple(exp_p), [0, 0])[0 if ok else 1] += 1
            if not ok:
                n_bad += 1
                L.out("  MISMATCH %s/%s: Executor %r, auditor point %r [%r, %r] at %s" % (
                    key, sk, {k: g.get(k) for k in ("purpose", "ci_percentiles", "point", "ci_low", "ci_high")},
                    mine["point"], mine["lo"], mine["hi"], exp_p))
            if key in PRIMARY or (key == "L-F:%s:D1-diff:0.80" % split):
                other = [2.5, 97.5] if exp_p == [1.25, 98.75] else [1.25, 98.75]
                o_lo, o_hi = L.percentile_b11(mine["sorted"], other[0]), L.percentile_b11(mine["sorted"], other[1])
                controls.append((key, sk, exp_p, g["ci_low"], g["ci_high"], other, o_lo, o_hi))
    L.out("%s: %d bootstraps recomputed (per seed and seed-average of every comparison and damage), %d comparison "
          "labels; by expected percentiles: %s" % (split, n_cmp, n_lab, {"%s/%s" % k: "%d equal, %d differ" % tuple(v)
                                                                          for k, v in sorted(by_pct.items())}))
    c(n_bad == 0, "%s: every CI (point, ci_low, ci_high, ci_percentiles, purpose) equals the auditor's at the expected "
                  "percentiles (%d mismatches)" % (split, n_bad))
    for key, sk, p, lo, hi, op, olo, ohi in controls:
        L.out("  control %s/%s: Executor [%.15f, %.15f] at %s; the same replicates at %s give [%.15f, %.15f]" % (
            key, sk, lo, hi, p, op, olo, ohi))
    c(all(abs(lo - olo) > TOL and abs(hi - ohi) > TOL for _, _, _, lo, hi, _, olo, ohi in controls),
      "%s: the other percentile pair gives a different interval for each control (the check discriminates)" % split)
    if split == "TEST":
        prim_seeds = [(k, s, comps[k][str(s)]["ci_percentiles"]) for k in sorted(PRIMARY) for s in SEEDS]
        L.out("  primary per-seed ci_percentiles: %s" % prim_seeds)
        c(all(p == [1.25, 98.75] for _, _, p in prim_seeds) and all(comps[k]["avg"]["ci_percentiles"] == [1.25, 98.75]
                                                                    for k in PRIMARY),
          "TEST primary family: per seed and seed-average at 1.25 / 98.75 (V1-I25)")
        c(all(comps[k]["primary"] is True for k in PRIMARY) and all(comps[k]["primary"] is False for k in want_c - PRIMARY),
          "TEST: exactly the two primary keys are marked primary")
sys.exit(c.result())
