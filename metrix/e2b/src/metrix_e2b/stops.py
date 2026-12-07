"""Stop codes of METRIX E2B (E2B protocol 11.2, 11.3; ARM_SPACE.json stop_codes).

E2 keeps the v1b events and actions of ST1, ST2, ST6, ST7, ST8, ST9, ST10, ST11, ST12, ST13, ST16, ST17, ST18 and ST20,
rewritten as protocol 11.2 states (ST1, ST2, ST7, ST10, ST11, ST12, ST13, ST20), and adds ST23-ST27; ST3, ST4, ST5,
ST14, ST15, ST19, ST21 and ST22 do not apply (no F@d0, Gate 0, Gate D, margin, L selection or iso point in E2).
Each check raises Stop (an errors.ProtocolStop) when its event holds; the exception carries the stop code, the status
and the action text: the E2 bullet of protocol 11.2 for the rewritten codes, the E2 table row for ST23-ST27, and the
v1b action (stops_v1b.action, read from the v1b / v1 / Pilot protocols at their freeze commits) for ST6, ST8, ST9,
ST16, ST17, ST18. The numbers come from contract_e2 (H, 0.875 H, the D1 TEST minimum, the ST25 bound) and, where E2
keeps v1b's, from the v1b contract (contract.v1b: the device check, the disk bound).

ST23-ST26 and the arm early end read only check values a_q (DEV; protocol 11 "第 11.2 节的判定只用 DEV(检查值
a_q),不看任何损伤数值"); the callers pass nothing else.

New module of E2; the verbatim v1b module is kept as stops_v1b.py (SUBMISSION_NOTE.md). Copied for E2B from
metrix/e2/src/metrix_e2/stops.py (commit 45a0c52): only the texts of ST23 and ST26 (COARSE_JUMP in place of OVERSHOOT;
E2B protocol 6.3 item 3) and the run name in the void texts changed; the protocol numbers are read from E2B's files.
"""
import math
from fractions import Fraction

from . import contract as C
from . import frozen as FZ
from . import stops_v1b as STV
from .errors import ProtocolStop, ST8Error

APPLIES = ("ST1", "ST2", "ST6", "ST7", "ST8", "ST9", "ST10", "ST11", "ST12", "ST13", "ST16", "ST17", "ST18", "ST20",
           "ST23", "ST24", "ST25", "ST26", "ST27")
NOT_APPLICABLE = ("ST3", "ST4", "ST5", "ST14", "ST15", "ST19", "ST21", "ST22")
E2_BULLETS = {"ST1": "- ST1:", "ST2": "- ST2:", "ST7": "- ST7:", "ST10": "- ST10:", "ST12": "- ST12:",
              "ST13": "- ST13:", "ST20": "- ST20:"}
E2_ROWS = ("ST23", "ST24", "ST25", "ST26", "ST27")
V1B_ACTIONS = ("ST6", "ST8", "ST9", "ST16", "ST17", "ST18")


class Stop(ProtocolStop):
    def __init__(self, code, status, action, message, reason=None, void=None):
        if code in NOT_APPLICABLE:
            raise ValueError("%s does not apply to E2 (protocol 11.2)" % code)
        super().__init__(code, status, "%s [%s]%s" % (message, action, " reason %s" % reason if reason else ""))
        self.action = action
        self.reason = reason
        self.void = void


def action(fz, code):
    """The action text of `code` (module docstring). `fz`: frozen_e2.E2Frozen."""
    if code in E2_ROWS:
        return C.protocol_row(fz.protocol_text, code).split(" | ")[1]
    if code == "ST11":
        line = C.protocol_line(fz.protocol_text, E2_BULLETS["ST7"])
        return "ST11:" + line.split("ST11:", 1)[1]
    if code in E2_BULLETS:
        return C.protocol_line(fz.protocol_text, E2_BULLETS[code])[len(E2_BULLETS[code]):].strip()
    if code in V1B_ACTIONS:
        from . import contract as V1B_C
        return "%s (v1b, kept by E2B protocol 11.2)" % STV.action(fz.v1b, V1B_C.load(fz.v1b), code)
    raise ValueError("no E2 action for %s" % code)


# ------------------------------------------------------------------------------------------ the inherited codes

def st1(fz, contract, leakage_report):
    """Protocol 11.2 ST1: a DEV part of L1-L8 over its limit at step 1 -> stop; no training; IMPLEMENTATION_FAIL."""
    over = sorted(c for c, x in leakage_report["checks"].items() if not x["within_limit"])
    if over or leakage_report["result"] != "PASS":
        raise Stop("ST1", "IMPLEMENTATION_FAIL", action(fz, "ST1"), "DEV leakage over limit: %s" % over)


def pn_ok(contract, summary):
    """Protocol 11.1 PN (= v1 G0.3 values): Acc(N, learned) in [0.15, 0.35], each learned stratum in [0.10, 0.40],
    unread in [0.10, 0.40], Acc_CB in [0.15, 0.35] (closed intervals, exact). Returns (satisfied, {item: [value,
    range, inside]})."""
    out, ok = {}, True
    pn = contract.pn
    items = [("acc_learned", pn["learned"])] + [("acc_learned:%s" % s, pn["stratum"])
                                                 for s in contract.v1b.statistics.strata]
    items += [("acc_unread", pn["unread"]), ("acc_cb", pn["cb"])]
    for key, (lo, hi) in items:
        v = Fraction(summary[key])
        inside = C.exact(lo) <= v <= C.exact(hi)
        ok = ok and inside
        out[key] = {"value": v, "range": [lo, hi], "inside": inside}
    return ok, out


def st2(fz, contract, pn_satisfied):
    """Protocol 11.2 ST2: PN not met at step 3 -> stop; no training; PIPELINE_NOT_QUALIFIED; no TEST."""
    if not pn_satisfied:
        raise Stop("ST2", "PIPELINE_NOT_QUALIFIED", action(fz, "ST2"), "N does not satisfy PN (protocol 11.1)")


def st6(fz, contract, values, what):
    """A non-finite value in a training run or an evaluation -> stop that run; IMPLEMENTATION_FAIL (v1b ST6)."""
    bad = [x for x in values if not math.isfinite(x)]
    if bad:
        raise Stop("ST6", "IMPLEMENTATION_FAIL", action(fz, "ST6"), "%s: %d non-finite values" % (what, len(bad)))


def st7(fz, contract, used_seconds, next_seconds=0.0):
    """Protocol 11.2 ST7: cumulative GPU time above H = 11.0 h, or a next step that would take it above -> stop
    (BLOCKED, v1b B16)."""
    limit = contract.compute.h_hours * 3600.0
    if used_seconds > limit or used_seconds + next_seconds > limit:
        raise Stop("ST7", "BLOCKED", action(fz, "ST7"), "GPU time %.0f s used + %.0f s next > H = %.0f s" % (
            used_seconds, next_seconds, limit))


def st8(fz, contract, device_name, total_memory, libraries=None):
    """v1b ST8: the device check (one A100 80GB) and the library versions (v1b DATA_MANIFEST.json, kept)."""
    c = contract.v1b.compute
    if device_name is None or not device_name.startswith(c.device_prefix) or total_memory < c.device_min_gib * 2 ** 30:
        raise Stop("ST8", "BLOCKED", action(fz, "ST8"), "device %r with %r bytes; required: name starting %r and at "
                   "least %d GiB" % (device_name, total_memory, c.device_prefix, c.device_min_gib))
    try:
        FZ.check_library_versions(fz.v1b.data_manifest, libraries)
    except ST8Error as e:
        raise Stop("ST8", "BLOCKED", action(fz, "ST8"), str(e)) from e


def st9(fz, contract, recorded_name, current_name):
    """v1b ST9: the full device name at the start of a run differs from the first record -> the whole E2 run is void;
    BLOCKED."""
    if recorded_name is None or current_name != recorded_name:
        raise Stop("ST9", "BLOCKED", action(fz, "ST9"), "device name %r, recorded %r" % (current_name, recorded_name),
                   void="all results of this E2B run")


def st10(fz, contract, executor_counts, auditor_counts, limits):
    """Protocol 11.2 ST10, the counts part (the generation part -- fewer than 60 kept D1 TEST windows in a domain,
    D2 TEST short of 700, a regenerated v1b TEST file with another hash, an E2 D1 TEST row used by the v1b TEST -- is
    raised by damage_e2 as damage_data.ST10Error): a TEST count over its limit (L6, L8 of D1 TEST on the kept
    windows: 0), or the L6 / L8 counts of the Executor and the data-auditor differ -> stop; no TEST evaluation;
    BLOCKED. Judged from the raw counts."""
    over = []
    for c, v in executor_counts.items():
        vals = v.values() if isinstance(v, dict) else [v]
        if any(x > limits[c] for x in vals):
            over.append(c)
    differ = [c for c in ("L6", "L8") if (auditor_counts or {}).get(c) != executor_counts.get(c)]
    if over or differ:
        raise Stop("ST10", "BLOCKED", action(fz, "ST10"), "TEST part over limit %s; Executor and data-auditor differ "
                   "on %s (Executor %r, data-auditor %r)" % (sorted(over), differ,
                                                            {c: executor_counts.get(c) for c in ("L6", "L8")},
                                                            auditor_counts))


def st11(fz, contract, estimate_hours):
    """Protocol 11.2 ST11: the preflight estimate (protocol 13 formula with the measured constants) above 0.875 x H =
    9.625 h -> stop (BLOCKED)."""
    bound = contract.compute.st11_fraction * contract.compute.h_hours
    if not math.isfinite(estimate_hours) or estimate_hours > bound:
        raise Stop("ST11", "BLOCKED", action(fz, "ST11"), "preflight estimate %.3f h > %g h" % (estimate_hours, bound))


def st13(fz, contract, test_read_before_freeze):
    """Protocol 11.2 ST13: TEST generated or read before results/selection_freeze_record.json is committed and pushed
    -> IMPLEMENTATION_FAIL; the results of this E2 run are void."""
    if test_read_before_freeze:
        raise Stop("ST13", "IMPLEMENTATION_FAIL", action(fz, "ST13"), "TEST before the selection freeze record",
                   void="all results of this E2B run")


def st17(fz, contract, termination_result):
    """v1b ST17: the termination check is neither PASS nor PASS_EARLY_STOP -> the machine is not terminated (no run
    status, V1-I19)."""
    if termination_result.get("result") not in ("PASS", "PASS_EARLY_STOP"):
        raise Stop("ST17", None, action(fz, "ST17"), "termination check %r: %d problems" % (
            termination_result.get("result"), len(termination_result.get("problems", []))))


def st18(fz, contract, free_bytes):
    """v1b ST18: before a checkpoint save, less free disk than 2 x 6.88 GB -> stop; BLOCKED; nothing is deleted."""
    need = contract.v1b.compute.disk_min_bytes
    if free_bytes < need:
        raise Stop("ST18", "BLOCKED", action(fz, "ST18"), "free disk %d bytes < %d" % (free_bytes, need))


def st20(fz, contract, problems):
    """Protocol 11.2 ST20: segment T not passed (v1b ST20: a part over 0.80 x total memory, an exception or a
    non-finite value, a state_sha256 that differs after a reload, data hashes other than the reference, the trial's GPU
    time over 0.5 h; E2: also E1 unequal or a Z condition of the trial unmet) -> the formal run does not start;
    BLOCKED; no redo on the same machine."""
    if problems:
        raise Stop("ST20", "BLOCKED", action(fz, "ST20"), "GPU trial: %s" % "; ".join(problems))


# ------------------------------------------------------------------------------------------------ ST23-ST27

def st23(fz, contract, seed, status):
    """Protocol 11.2 ST23: an F stage-1 seed is not REACHED (NEVER or COARSE_JUMP; from its checks) -> stop; the other F
    seeds and segments 3-7 not run; the selection freeze record is written; NOT_REACHED; no TEST."""
    if status["status"] != "REACHED":
        raise Stop("ST23", "NOT_REACHED", action(fz, "ST23"), "F stage 1 seed %d: %s (%s)" % (
            seed, status["status"], status.get("reason")))


def st24(fz, contract, seed, problems):
    """Protocol 11.2 ST24: a condition of Z (protocol 8 (i), (ii)) not met -> stop; IMPLEMENTATION_FAIL; no TEST."""
    if problems:
        raise Stop("ST24", "IMPLEMENTATION_FAIL", action(fz, "ST24"), "Z seed %d: %s" % (seed, "; ".join(problems)))


def forgetting(contract, stage1_end_acq1, fseq_end_acq1):
    """Protocol 11.2 ST25: (1/3) sum_s [Acq1(F stage-1 end check) - Acq1(F-seq end check)], exact (check values). The
    two dicts map each seed to its exact check value."""
    seeds = contract.seeds
    for s in seeds:
        for v in (stage1_end_acq1[s], fseq_end_acq1[s]):
            if type(v) is not Fraction:
                raise ValueError("ST25 reads exact check values (got %r)" % (v,))
    return sum((stage1_end_acq1[s] - fseq_end_acq1[s] for s in seeds), Fraction(0)) / len(seeds)


def st25(fz, contract, mean_forgetting):
    """Protocol 11.2 ST25: at the end of segment 3 (F-seq comparable) the mean DEV forgetting < 0.10 -> stop;
    segments 4-7 not run; the selection freeze record is written; NO_FORGETTING; no TEST."""
    if mean_forgetting < contract.metrics.forgetting_min:
        raise Stop("ST25", "NO_FORGETTING", action(fz, "ST25"), "mean forgetting %s < %s" % (
            mean_forgetting, contract.metrics.forgetting_min))


def st26(fz, contract, seed, status):
    """Protocol 11.2 ST26: F-seq not comparable (a seed's stage 2 NEVER or COARSE_JUMP) -> stop; the other F-seq seeds
    and segments 4-7 not run; the selection freeze record is written; NOT_REACHED; no TEST."""
    if status["status"] != "REACHED":
        raise Stop("ST26", "NOT_REACHED", action(fz, "ST26"), "F-seq seed %d stage 2: %s (%s)" % (
            seed, status["status"], status.get("reason")))


def st27(fz, contract, problems):
    """Protocol 11.2 ST27: an equality check E2 (state_sha256 after a reload) or E3 (start checkpoint of a stage) does
    not hold -> stop; IMPLEMENTATION_FAIL; no TEST."""
    if problems:
        raise Stop("ST27", "IMPLEMENTATION_FAIL", action(fz, "ST27"), "; ".join(problems))
