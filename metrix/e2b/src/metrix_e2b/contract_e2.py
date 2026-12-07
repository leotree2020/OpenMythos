"""The E2B contract: every number of the frozen E2B protocol the implementation uses, read from the four E2B JSON files
at the E2B freeze commit (frozen_e2.load). New module of E2; the values E2 keeps from v1b ("沿用 v1b": the training contract
except the stage changes, the evaluation input conventions, the bootstrap, the PN ranges = v1 G0.3, the device check,
the determinism settings) come from contract.load(fz.v1b), a verbatim copy of the v1b contract module.

Where a number is stated inside a sentence of a JSON field, the sentence is matched in full (contract.fullmatch_frozen)
and the number taken from it; numbers stated twice (JSON and protocol, or two JSON fields) are checked equal.

Copied from metrix/e2/src/metrix_e2/contract_e2.py (commit 45a0c52; SUBMISSION_NOTE.md) and changed for E2B only where
the E2B protocol changed the numbers it reads: the checks (Checks: coarse every 6 steps in every stage, FINE every step,
the per-stage threshold T, no overshoot tolerance; Stage without tau_os; S_max no longer a check step), Z's coarse check
steps 6, 12, 18 of its 30 steps, the compute constants (t_coarse, t_fine) and H = 12.0 h, the GPU trial's checks
(coarse at 6 and 12, forced FINE at 7-11).
"""
import re
from dataclasses import dataclass
from fractions import Fraction

from . import contract as C
from .errors import ImplementationFail

NUM = C.NUM
_fm = C.fullmatch_frozen


def _eq(a, b, what):
    if a != b:
        raise ImplementationFail("%s: the frozen files disagree (%r vs %r)" % (what, a, b))
    return a


def _frac(text, what):
    m = re.fullmatch(r"(\d+)/(\d+)", text)
    if m is None:
        raise ImplementationFail("%s: %r is not a fraction a/b" % (what, text))
    return Fraction(int(m.group(1)), int(m.group(2)))


@dataclass(frozen=True)
class Stage:
    """One stage kind of protocol 5.2 (ARM_SPACE.json stages)."""
    key: str                    # F-stage1, F-seq.stage2, F-rep4.stage2, F-rep1.stage2, F-cons.stage3, A-stage1, A-seq.stage2
    number: int                 # 1, 2 or 3
    method: str                 # F or A
    parts: tuple                # ((stream key, rows per step), ...) in batch order: batch-2 / main part first
    target: str                 # Acq1 or Acq2
    s_max: int


@dataclass(frozen=True)
class Streams:
    purposes: dict              # stream key -> purpose with <k>: stage1, stage2, replay, stage3
    rows: int                   # 120 rows per batch


@dataclass(frozen=True)
class Checks:
    coarse: int                 # 6 (every stage: coarse checks at 6, 12, 18, ...)
    fine: int                   # 1 (a FINE check every step after the switch)
    threshold: dict             # stage number -> T: 1 -> 2/5, 2 -> 1/5, 3 -> 1/5 (exact; protocol 6.2)
    stop_level: Fraction        # 4/5
    denominator: int            # 240 (exact multiples of 1/240)


@dataclass(frozen=True)
class Zcontrol:
    steps: int                  # 30
    checks: tuple               # 6, 12, 18 (coarse)
    learning_rate: float        # 0


@dataclass(frozen=True)
class Rag:
    top_k: int                  # 4
    word_pattern: str           # [0-9a-z]+


@dataclass(frozen=True)
class Metrics:
    m_r: Fraction               # 0.05
    match_tol: Fraction         # 0.05
    ci_primary: tuple           # (0.625, 99.375)
    ci95: tuple                 # (2.5, 97.5)
    forgetting_min: Fraction    # ST25: 1/10
    t1_lower_min: float         # 0.30
    family: tuple               # ((X, Y, metric, batch), ...) in ARM_SPACE order
    match_arms: tuple
    fixed_cons: str             # the fixed sentence of protocol 10.2
    fixed_rag: str              # the fixed sentence of protocol 10.8


@dataclass(frozen=True)
class Damage:
    d1_test_positions: tuple    # (125, 199)
    d1_test_min: int            # 60
    d1_test_max: int            # 75
    d2_dev_items: int           # 700
    d2_test_items: int          # 700
    d2_dev_purpose: str
    d2_test_purpose: str
    d2_validation_rows: int     # 1531
    d2_test_rows: int           # 14042
    v1b_general_test_sha256: str
    v1b_d2_test_sha256: str


@dataclass(frozen=True)
class Compute:
    h_hours: float              # 12.0 (ST7)
    st11_fraction: float        # 0.875
    constants: dict             # t_F, t_A, t_coarse, t_fine, t_ev, t_load, t_save, t_reload, G (seconds; planning values)
    kappa: float                # RAG input-token ratio
    test_ratio: float           # 1.26
    rag_test_factor: float      # 1.5 (x kappa)
    upper_counts: dict
    upper_hours: dict
    trial_cap_hours: float      # 0.5
    memory_fraction: Fraction   # 0.80
    disk_checkpoints: int
    disk_gb_each: float


@dataclass(frozen=True)
class Trial:
    seed: int                   # 909
    steps: int                  # 12
    check_steps: tuple          # 6, 12 (coarse)
    forced_fine: tuple          # 7, 8, 9, 10, 11 (FINE, target batch; the 7 trained parts other than Z)


@dataclass(frozen=True)
class Contract:
    v1b: object                 # contract.Contract of the v1b view (evaluation, statistics, training, gate0, compute)
    seeds: tuple                # 101, 202, 303
    data_seed: int
    lr: dict                    # F, A
    weight_decay: dict
    anchor_lambda: float
    batch: int                  # 8
    warmup: int                 # 30
    stages: dict                # key -> Stage
    arms: dict                  # arm -> tuple of stage keys
    streams: Streams
    checks: Checks
    z: Zcontrol
    rag: Rag
    metrics: Metrics
    damage: Damage
    compute: Compute
    trial: Trial
    pn: dict                    # learned, stratum, unread, cb ranges (v1 G0.3)
    preflight_steps: int        # protocol 12 step 2: F and A each the first 20 steps (= v1b's preflight steps)


STAGE_NUMBER = {"F-stage1": 1, "A-stage1": 1, "F-seq.stage2": 2, "F-rep4.stage2": 2, "F-rep1.stage2": 2,
                "A-seq.stage2": 2, "F-cons.stage3": 3}
PART_STREAM = {"batch1": None, "batch2": "stage2", "batch1_replay": "replay"}


def _stages(arm):
    out = {}
    if "overshoot_tolerance" in arm["acquisition_check"]:
        raise ImplementationFail("ARM_SPACE.json acquisition_check has an overshoot tolerance (E2B protocol 6.3 item 4)")
    for key, st in arm["stages"].items():
        n = _eq(STAGE_NUMBER.get(key), int(key[-1]) if key[-1].isdigit() else None, "stage number of %s" % key)
        parts = []
        for part, m in st["per_step"].items():
            stream = PART_STREAM[part] or ("stage1" if n == 1 else "stage3")
            parts.append((stream, m))
        _eq(sum(m for _, m in parts), 8, "%s rows per step" % key)
        target = _eq(st["target"], "Acq1" if n in (1, 3) else "Acq2", "%s target" % key)
        _fm(r"first check with %s >= 0\.80" % target, st["stop"], "%s.stop" % key)
        out[key] = Stage(key=key, number=n, method=st["method"], parts=tuple(parts), target=target, s_max=st["S_max"])
    return out


def _purposes(dm):
    p = dm["seeds"]["purposes"]
    out = {}
    for key, field in (("stage1", "stage1_order"), ("stage2", "stage2_order"), ("replay", "replay_order"),
                       ("stage3", "stage3_order")):
        out[key] = _fm(r"TRAIN_SEED, '([a-z0-9:]+:<k>)' \(.*\)", p[field], "seeds.purposes.%s" % field).group(1)
    _fm(r"for n rows and m rows per step: the permutations P_k = rng_rule\(seed, purpose with <k> = k\)\.shuffle\(list"
        r"\(range\(n\)\)\), k = 1, 2, \.\.\., joined; step s \(from 1 within the stage\) takes stream positions "
        r"\(s - 1\) \* m \.\. s \* m - 1 \(protocol 5\.3\);.*", p["stream_rule"], "seeds.purposes.stream_rule")
    return out


def load(fz):
    """The E2 contract of an E2Frozen (frozen_e2.load)."""
    v1b = C.load(fz.v1b)
    arm, dm, sm, dmg = fz.arm_space, fz.data_manifest, fz.split_manifest, fz.damage_manifest
    seeds = tuple(_eq(arm["seeds"], dm["seeds"]["TRAIN_SEEDS"], "TRAIN_SEEDS"))
    _eq(seeds, tuple(v1b.training_seeds), "TRAIN_SEEDS (E2 vs v1b)")
    _eq(dm["seeds"]["BOOTSTRAP_SEED"], v1b.statistics.bootstrap_seed, "BOOTSTRAP_SEED (E2 vs v1b)")
    _eq(dm["seeds"]["CANDIDATE_SEED"], fz.v1b.seeds["CANDIDATE_SEED"], "CANDIDATE_SEED (E2 vs v1b)")
    _eq(dm["seeds"]["TRIAL_SEED"], v1b.gpu_trial.seed, "TRIAL_SEED (E2 vs v1b)")
    cf = arm["configs"]
    lr = {"F": _eq(cf["F"]["learning_rate"], v1b.methods["F"].learning_rate, "F learning rate"),
          "A": _eq(cf["A"]["learning_rate"], v1b.methods["A"].learning_rate, "A learning rate")}
    wd = {"F": cf["F"]["weight_decay"], "A": cf["A"]["weight_decay"]}
    lam = _eq(cf["A"]["lambda"], v1b.methods["A"].anchor_lambda, "A lambda")
    tc = arm["training_contract"]
    warm = int(_fm(r"every stage: lr\(s\) = peak \* s / (\d+) for s <= (\d+), lr\(s\) = peak for s > (\d+); s = optimizer "
                   r"step within the stage, from 1", tc["warmup"], "training_contract.warmup").group(1))
    _eq(warm, v1b.training.warmup_steps, "warmup steps (E2 vs v1b)")
    _fm(r"AdamW, betas \(0\.9, 0\.999\), eps 1e-8; a new optimizer \(empty state\) at the start of every stage",
        tc["optimizer"], "training_contract.optimizer")
    _eq((tuple(v1b.training.betas), v1b.training.eps), ((0.9, 0.999), 1e-8), "AdamW betas / eps (E2 vs v1b)")
    _fm(r"A: step s of a stage uses documents \(4\*s \+ i\) mod 512, i = 0\.\.3", tc["anchor_schedule"],
        "training_contract.anchor_schedule")
    _eq(v1b.training.anchor_schedule, (4, 512, 3), "anchor schedule (E2 vs v1b)")
    batch = tc["batch_size_statements"]
    purposes = _purposes(dm)
    stages = _stages(arm)
    arms = {a: tuple(v["stages"]) for a, v in arm["arms"].items()}
    _eq(sorted(arms), sorted(["F-seq", "F-rep4", "F-rep1", "F-cons", "A-seq"]), "arms")
    ac = arm["acquisition_check"]
    ci = ac["coarse_interval_steps"]
    coarse = _eq(ci["stage1"], _eq(ci["stage2"], ci["stage3"], "coarse interval (stages 2, 3)"),
                 "coarse interval (stages 1, 2)")
    thr = {n: _frac(ac["fine_threshold"]["stage%d" % n], "fine_threshold.stage%d" % n) for n in (1, 2, 3)}
    checks = Checks(coarse=coarse, fine=ac["fine_interval_steps"], threshold=thr,
                    stop_level=_frac(ac["stop_level"], "stop_level"), denominator=240)
    _eq((checks.coarse, checks.fine, checks.stop_level), (6, 1, Fraction(4, 5)), "check intervals and stop level")
    m = _fm(r"every stage: coarse checks at q in \{(\d+), (\d+), (\d+), \.\.\.\}; after the first coarse check with T <= a < "
            r"4/5 a per-step check at every step from the next step until the stop, also if a falls back below T, no "
            r"further coarse check; T = (\d+/\d+) \(stage 1, a >= (\d+)/240\), (\d+/\d+) \(stages 2 and 3, a >= "
            r"(\d+)/240\), exact; a0 >= 4/5: 0 steps \(rule\); T <= a0 < 4/5: per-step checks from step 1, no coarse "
            r"check; a0 < T: coarse zone from the start; training up to S_max, no extra check at S_max \(.*\)",
            ac["schedule"], "acquisition_check.schedule")
    _eq(tuple(int(m.group(i)) for i in (1, 2, 3)), (coarse, 2 * coarse, 3 * coarse), "schedule: coarse steps")
    _eq((_frac(m.group(4), "T1"), Fraction(int(m.group(5)), 240), _frac(m.group(6), "T2"), Fraction(int(m.group(7)), 240)),
        (thr[1], thr[1], thr[2], thr[2]), "schedule: T")
    _eq(thr[2], thr[3], "T of stages 2 and 3")
    _fm(r"s\* = the first per-step check \(per-step zone\) with a >= 0\.80: REACHED, no overshoot limit; then the "
        r"other-batch scoring, save, full DEV evaluation, stop; COARSE_JUMP: a coarse check \(not in the per-step zone\) "
        r"with a >= 0\.80 -> NOT_REACHED, stop; checkpoint saved and full DEV evaluation as usual, not compared .*; NEVER: "
        r"no check with a >= 0\.80 up to S_max -> NOT_REACHED, no save, no full evaluation; .*OVERSHOOT and tau_OS are "
        r"removed .*", ac["rule"], "acquisition_check.rule")
    for needle in ("从第 %d 步起每 %d 步一次粗检" % (coarse, coarse),
                   "T:阶段 1 为 %d/%d = 0.40(a ≥ %d/240);阶段 2、3 为 %d/%d = 0.20(a ≥ %d/240)" % (
                       thr[1].numerator, thr[1].denominator, thr[1] * 240, thr[2].numerator, thr[2].denominator,
                       thr[2] * 240)):
        if needle not in fz.protocol_text:
            raise ImplementationFail("protocol 6.2: %r not found (the check numbers of ARM_SPACE.json)" % needle)
    z = arm["references"]["Z"]
    zsteps = int(_fm(r"negative control per seed: from the F-stage1 checkpoint, the F-seq stage-2 code path \(new "
                     r"optimizer, warmup, batch-2 stream of the seed\) with learning rate 0 for (\d+) steps", z["what"],
                     "references.Z.what").group(1))
    zc = Zcontrol(steps=zsteps, checks=tuple(z["checks"]), learning_rate=0.0)
    _eq(zc.checks, tuple(coarse * k for k in range(1, len(zc.checks) + 1)), "Z: checks at the coarse check steps")
    _eq(zc.checks[-1] <= zsteps, True, "Z: checks within its steps")
    _fm(r"coarse checks \(batch 1 and batch 2 each as one group, 480 questions; protocol 6\.1\)", z["check_kind"],
        "references.Z.check_kind")
    if "在第 %s 步(与第 6.2 节的粗检步一致)各做一次粗检" % "、".join(str(q) for q in zc.checks) not in fz.protocol_text:
        raise ImplementationFail("protocol 8: Z's check steps %r not found" % (zc.checks,))
    rg = arm["references"]["RAG"]
    k = int(_fm(r"sort by score descending, then library index ascending; the first (\d+); no score floor \(unread "
                r"questions also get \d+\)", rg["selection"], "references.RAG.selection").group(1))
    _fm(r"set of the maximal runs matching \[0-9a-z\]\+ in text\.lower\(\)", rg["words"], "references.RAG.words")
    mt = arm["metrics"]
    pf = mt["primary_family"]
    _fm(r"98\.75% \(Bonferroni over 4; percentiles 0\.625 and 99\.375\)", pf["interval"], "primary_family.interval")
    fam = []
    for c in pf["comparisons"]:
        x, y = _fm(r"(\S+) - (F-seq)", c["name"], "primary comparison name").groups()
        metric, unit = {"R (end-point Acq1)": ("R", 1), "Acq2 (end-point Acq2)": ("Acq2", 2)}[c["metric"]]
        _eq(c["unit"], "the 120 batch-%d facts" % unit, "primary comparison %s unit" % c["name"])
        fam.append((x, y, metric, unit))
    match_tol = Fraction(_fm(r"\|Acq2_TEST\(X\) - Acq2_TEST\(F-seq\)\| > ([0-9.]+) \(seed-average, exact\) -> MATCH_FAILED",
                             mt["matching"]["rule"], "matching.rule").group(1))
    st25 = _frac(_fm(r"end of segment 3: mean over the three seeds of \[Acq1\(F-stage1 end check\) - Acq1\(F-seq end "
                     r"check\)\] < (\d+/\d+) \(exact\) -> stop; NO_FORGETTING; no TEST", arm["stop_codes"]["ST25"],
                     "stop_codes.ST25").group(1), "ST25")
    t1 = float(_fm(r"TEST: seed-average Acq1\(F-stage1 end\) - Acq1\(N\), 95% interval lower bound >= ([0-9.]+)",
                   arm["qualification"]["T1"], "qualification.T1").group(1))
    metrics = Metrics(m_r=Fraction(repr(pf["m_R"])), match_tol=match_tol, ci_primary=(0.625, 99.375),
                      ci95=tuple(v1b.statistics.ci95), forgetting_min=st25, t1_lower_min=t1, family=tuple(fam),
                      match_arms=tuple(mt["matching"]["arms"]), fixed_cons=pf["F-cons_R"]["fixed_sentence"],
                      fixed_rag=mt["rag_comparison"]["fixed_sentence"])
    if metrics.fixed_cons not in fz.protocol_text or metrics.fixed_rag not in fz.protocol_text:
        raise ImplementationFail("a fixed sentence of ARM_SPACE.json is not in the protocol (10.2, 10.8)")
    d1t = dmg["d1"]["test"]
    d2 = dmg["d2"]
    lo, hi = (int(x) for x in _fm(r"(\d+) to (\d+) \(the windows kept after the exclusions, out of the 75 rows at "
                                  r"positions 125-199\); fewer than (?:\d+) kept in a domain -> ST10",
                                  d1t["per_domain"], "d1.test.per_domain").groups())
    _eq(int(re.search(r"fewer than (\d+) kept", d1t["per_domain"]).group(1)), lo, "D1 TEST minimum")
    pos = tuple(d1t["pool_positions"])
    _eq(pos[1] - pos[0] + 1, hi, "D1 TEST positions vs maximum")
    for needle in ("任一领域保留的窗口数 < %d → ST10" % lo, "D1 TEST 某个领域保留的窗口数 < %d" % lo):
        if needle not in fz.protocol_text:
            raise ImplementationFail("protocol 4.2 / 11.2: %r not found (the ST10 bound of D1 TEST)" % needle)
    dev_purpose, dev_rows = _fm(r"rng_rule\(20261206, '([^']+)'\)\.shuffle\(list\(range\((\d+)\)\)\)", d2["dev"]["order"],
                                "d2.dev.order").groups()
    test_purpose, test_rows = _fm(r"rng_rule\(20261206, '([^']+)'\)\.shuffle\(list\(range\((\d+)\)\)\)",
                                  d2["test"]["order"], "d2.test.order").groups()
    _eq(dm["seeds"]["DATA_SEED"], 20261206, "DATA_SEED")
    v1b_test = dmg["excluded_units"]["v1b_test"]
    damage = Damage(d1_test_positions=pos, d1_test_min=lo, d1_test_max=hi, d2_dev_items=d2["dev"]["items"],
                    d2_test_items=d2["test"]["items"], d2_dev_purpose=dev_purpose, d2_test_purpose=test_purpose,
                    d2_validation_rows=int(dev_rows), d2_test_rows=int(test_rows),
                    v1b_general_test_sha256=v1b_test["general_test.jsonl_sha256"],
                    v1b_d2_test_sha256=v1b_test["d2_test.jsonl_sha256"])
    cp = arm["compute"]
    gpu = arm["gpu"]
    h = _eq(gpu["H_hours"], 12.0, "H")
    if "H = %.1f 小时" % h not in fz.protocol_text:
        raise ImplementationFail("protocol 13, 15: H = %.1f h not found" % h)
    frac = float(_fm(r"([0-9.]+) x H = ([0-9.]+) h", gpu["ST11_bound"], "gpu.ST11_bound").group(1))
    _eq(frac * h, float(_fm(r"[0-9.]+ x H = ([0-9.]+) h", gpu["ST11_bound"], "gpu.ST11_bound").group(1)), "ST11 bound")
    mem = Fraction(_fm(r"GPU trial, seed (\d+), not part of the formal run, not counted in H, limit ([0-9.]+) h, memory "
                       r"line ([0-9.]+) x total; .*", arm["segments"]["T"], "segments.T").group(3))
    tseed, tcap = (_fm(r"GPU trial, seed (\d+), not part of the formal run, not counted in H, limit ([0-9.]+) h, .*",
                       arm["segments"]["T"], "segments.T").groups())
    _eq(int(tseed), dm["seeds"]["TRIAL_SEED"], "trial seed")
    _eq(mem, v1b.compute.preflight_memory_fraction, "memory line (E2 vs v1b)")
    consts = dict(cp["constants_seconds"])
    consts.pop("source")
    compute = Compute(h_hours=h, st11_fraction=frac, constants=consts, kappa=float(cp["kappa_rag"]),
                      test_ratio=cp["test_ratio"], rag_test_factor=float(_fm(r"([0-9.]+) x kappa",
                                                                             cp["rag_test_ratio"],
                                                                             "rag_test_ratio").group(1)),
                      upper_counts=dict(cp["upper_counts"]), upper_hours=dict(cp["upper_hours"]),
                      trial_cap_hours=float(tcap), memory_fraction=mem, disk_checkpoints=cp["disk"]["checkpoints"],
                      disk_gb_each=cp["disk"]["gb_each"])
    tm = _fm(r"GPU trial, .*; the 7 trained parts that check \(F stage 1, F-seq, F-rep4, F-rep1, F-cons stage 3, A stage "
             r"1, A stage 2\) coarse-check at (\d+) and (\d+) and are forced to per-step target-batch checks at (\d+)-(\d+) "
             r"\(.*\); Z coarse-checks at (\d+) and (\d+); F stage 1 (\d+) steps \(forced save \+ full DEV evaluation\); "
             r"E1 rerun without checks; .*", arm["segments"]["T"], "segments.T (checks of the trial)")
    c6, c12, f0, f1, z6, z12, tsteps = (int(tm.group(i)) for i in range(1, 8))
    _eq((z6, z12), (c6, c12), "segments.T: Z's checks")
    trial = Trial(seed=int(tseed), steps=tsteps, check_steps=(c6, c12), forced_fine=tuple(range(f0, f1 + 1)))
    _eq((trial.steps, trial.check_steps, trial.forced_fine), (12, (6, 12), (7, 8, 9, 10, 11)), "segments.T numbers")
    for needle in ("在第 6、12 步粗检(两批各一组),并在第 7–11 步强制做目标批的逐步检查", "Z 只在第 6、12 步粗检"):
        if needle not in fz.protocol_text:
            raise ImplementationFail("protocol 12 segment T: %r not found" % needle)
    g0 = v1b.gate0
    pn = {"learned": g0.g3_learned, "stratum": g0.g3_stratum, "unread": g0.g3_unread, "cb": g0.g3_cb}
    iv = r"\[%s, %s\]" % (NUM, NUM)
    stated = _fm(r"N on DEV: Acc learned in %s, each stratum in %s; unread in %s; Acc_CB in %s \(v1 G0\.3 values\); "
                 r"else ST2" % (iv, iv, iv, iv), arm["qualification"]["PN"], "qualification.PN").groups()
    _eq(tuple(float(x) for x in stated), tuple(x for r in pn.values() for x in r), "qualification.PN vs v1 G0.3")
    _eq(sm["batches"]["count_per_batch"], 120, "rows per batch")
    pre = [int(x) for x in re.findall(r"F、A 各前 (\d+) 步计时\(阶段 1 的流\)", fz.protocol_text)]
    if len(pre) != 1:
        raise ImplementationFail("protocol 12 step 2: the preflight step count is not stated once (%r)" % pre)
    _eq(pre[0], v1b.preflight_steps, "preflight steps (E2 vs v1b)")
    return Contract(v1b=v1b, seeds=seeds, data_seed=dm["seeds"]["DATA_SEED"], lr=lr, weight_decay=wd,
                    anchor_lambda=lam, batch=batch, warmup=warm, stages=stages, arms=arms,
                    streams=Streams(purposes=purposes, rows=120), checks=checks, z=zc, rag=Rag(top_k=k,
                                                                                              word_pattern="[0-9a-z]+"),
                    metrics=metrics, damage=damage, compute=compute, trial=trial, pn=pn,
                    preflight_steps=pre[0])
