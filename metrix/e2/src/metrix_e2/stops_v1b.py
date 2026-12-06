"""Stop conditions ST1-ST22 of METRIX E1-V1B.

E2 uses only action() of this module (stops.py: the action texts of the v1b stops E2 keeps); the checks st1-st22
below are v1b's and no E2 code calls them (code-reviewer work commit 1, round 1).

v1b section 13 (v1 section 13 kept except the replaced ST7, ST9, ST11, ST12 (2), ST17, ST19 and the new ST20, ST21,
ST22; the ST3 object is F@d0 seed 101), v1 section 13 (ST1-ST13 as in Pilot section 11 with the E1-V1 changes;
ST14-ST19), section 9.6 (statuses; IMPLEMENTATION_FAIL also for G-D1 / G-D4, ST13, ST15, ST16; BLOCKED also for the
D1 / D2 part of ST10, ST18 and, v1b, ST20), interpretations B14 and B16 (statuses the Pilot section 11 does not state).
Each check raises Stop (an errors.ProtocolStop) when its event holds; the exception carries the stop code, the status,
the action text of the frozen protocols (the v1b row or replacement sentence where v1b replaces or adds a stop; the v1
row for ST14-ST16 and ST18; the v1 bullet where v1 section 13 changes a stop; the Pilot row, read from the Pilot freeze
commit, otherwise) and `void` (ST9, ST13: the results of this E1-V1B are void; ST15: the Gate M results are void).
ST21 and ST22 carry the final status NOT_REACHED that their rows state (interpretation V1B-I3). Thresholds come from
metrix_e1v1b.contract.

ST12 is raised by frozen.py and data.py (errors.ST12Error). ST15 and ST16 are prevented before the action runs:
require_margin_record() refuses training from section 10 step 6 while results/margin_record.json is not committed and
pushed (BLOCKED, no stop code: ST15 is the event "the training ran without it", which the refusal prevents;
interpretation V1-I18, as V1-I1 for ST16).

Copied from metrix/e1-v1/src/metrix_e1v1/stops.py (commit a8de7a43; SUBMISSION_NOTE.md) and rewritten for the v1b
stops.
"""
import math
import re

from . import contract as C
from . import frozen as FZ
from .errors import ProtocolStop, ST8Error

CODES = tuple("ST%d" % i for i in range(1, 23))
# v1 section 13: the stops whose event or action E1-V1 changes, with the start of their bullet (v1 text).
V1_BULLETS = {"ST1": "- ST1:", "ST3": "- ST3:", "ST7": "- ST7:", "ST9": "- ST9:", "ST10": "- ST10:", "ST11": "- ST11:",
              "ST12": "- ST12:", "ST13": "- ST13:"}
V1_ROWS = ("ST14", "ST15", "ST16", "ST18")
# v1b section 13: the replaced bullets and rows (the start of the v1b bullet), and the new rows.
V1B_REPLACED = {"ST7": "- ST7(第 6 项)", "ST9": "- ST9(第 7 项)", "ST11": "- ST11(第 6 项)", "ST12": "- ST12 (2)(第 1 项)",
                "ST17": "- ST17(第 8 项)", "ST19": "- ST19(第 3 项)"}
V1B_ROWS = ("ST20", "ST21", "ST22")


class Stop(ProtocolStop):
    def __init__(self, code, status, action, message, reason=None, void=None):
        super().__init__(code, status, "%s [%s]%s" % (message, action, " reason %s" % reason if reason else ""))
        self.action = action
        self.reason = reason
        self.void = void


def replacement(fz, code):
    """The replacement text of a v1b section 13 bullet: the part inside 「…」 after '替换为:'."""
    line = C.protocol_line(fz.protocol_text, V1B_REPLACED[code])
    m = re.fullmatch(r".*替换为:「(.*)」(?:。)?", line)
    if m is None:
        raise ValueError("v1b section 13 bullet of %s has no replacement 「…」" % code)
    return m.group(1)


def action(fz, contract, code):
    """The action text of `code`: ST20-ST22 the v1b table row; ST17, ST19 the action cell of the v1b replacement row;
    ST7, ST9, ST11, ST12 the v1b replacement sentence (ST9: its action after '→'); ST14-ST16, ST18 the v1 table row;
    ST3 the action of v1b section 10 step 6 (st3_action); a v1 bullet that restates the action ('事件 → 动作': ST1)
    its action; otherwise the action cell of the Pilot row (Pilot freeze commit), with the v1 change of the event or
    bound appended when v1 section 13 states one (ST10, ST13)."""
    if code in V1B_ROWS:
        return C.protocol_row(fz.protocol_text, code).split(" | ")[1]
    if code in ("ST17", "ST19"):
        cells = replacement(fz, code).strip("| ").split(" | ")
        return cells[2]
    if code == "ST3":
        return st3_action(fz, contract)
    if code in ("ST7", "ST9", "ST11", "ST12"):
        rep = replacement(fz, code)
        if code == "ST9":
            return rep.split("→", 1)[1].strip()
        if code == "ST12":
            whole = C.protocol_line(fz.v1_protocol_text, V1_BULLETS["ST12"])[len(V1_BULLETS["ST12"]):].strip()
            return "%s (v1b section 13 ST12 (2): %s)" % (whole.split("→", 1)[1].strip(), rep)
        cells = C.protocol_row(contract.pilot.protocol_text, code).split(" | ")
        return "%s (v1b section 13: %s)" % (cells[1], rep)
    if code in V1_ROWS:
        return C.protocol_row(fz.v1_protocol_text, code).split(" | ")[1]
    bullet = None
    if code in V1_BULLETS:
        bullet = C.protocol_line(fz.v1_protocol_text, V1_BULLETS[code])[len(V1_BULLETS[code]):].strip()
        if "→" in bullet:
            return bullet.split("→", 1)[1].strip()
    cells = C.protocol_row(contract.pilot.protocol_text, code).split(" | ")
    if len(cells) != 2:
        raise ValueError("Pilot protocol row %s does not have an event and an action cell" % code)
    return cells[1] if bullet is None else "%s (E1-V1 section 13: %s)" % (cells[1], bullet)


ST3_STEP6 = (r"6\. F@d0 的种子 101\(\d+ 步,第 6\.3 节\);ST3:`Acc_CB\(F@d0\)` < [0-9.]+ 或 `Acq\(F@d0\)` < [0-9.]+ → "
             r"(停,不跑其余训练)。然后 F@d0 的种子 202、303;S、Y 各三个种子\(到 d0\)。.*")


def st3_action(fz, contract):
    """ST3's action: '停,不跑其余训练' read from v1b section 10 step 6 (F@d0 seed 101) -- no further training at all,
    F@d0 seeds 202 and 303, S, Y, the L selection and the main runs included (as the v1 reading, Review Gate ruling on
    v1 stage B, item 7, IB-55) -- with the v1 bullet of section 13 (the object; v1b: F@d0 seed 101) and, for
    reference, the action cell of the Pilot row."""
    act = C.fullmatch_frozen(ST3_STEP6, C.protocol_line(fz.protocol_text, "6. F@d0 的种子 101"),
                             "v1b section 10 step 6 (ST3)").group(1)
    bullet = C.protocol_line(fz.v1_protocol_text, V1_BULLETS["ST3"])[len(V1_BULLETS["ST3"]):].strip()
    pilot = C.protocol_row(contract.pilot.protocol_text, "ST3").split(" | ")[1]
    return "%s (v1b section 10 step 6: no further training, F@d0 seeds 202 and 303, S, Y, L selection and main runs " \
           "included; v1 section 13: %s; v1b section 13: the object is F@d0 seed 101; Pilot section 11 row: %s)" % (
               act, bullet, pilot)


def st1(fz, contract, leakage_report):
    """Section 10 step 1: a DEV-part leakage check over its limit -> stop; no training; IMPLEMENTATION_FAIL."""
    over = sorted(c for c, x in leakage_report["checks"].items() if not x["within_limit"])
    if over or leakage_report["result"] != "PASS":
        raise Stop("ST1", "IMPLEMENTATION_FAIL", action(fz, contract, "ST1"), "DEV leakage over limit: %s" % over)


def st2(fz, contract, g03_satisfied):
    """Section 10 step 3: N does not satisfy G0.3 -> stop; no training; PIPELINE_NOT_QUALIFIED (recalibration)."""
    if not g03_satisfied:
        raise Stop("ST2", "PIPELINE_NOT_QUALIFIED", action(fz, contract, "ST2"), "N does not satisfy G0.3")


def st3(fz, contract, acc_cb_f101_d0, acq_f101_d0):
    """Section 10 step 6: F seed 101 at d0 has Acc_CB below the bound or Acq below the bound -> stop; no other
    training, F seeds 202 and 303 included (st3_action; Review Gate ruling on stage B item 7) (B16:
    PIPELINE_NOT_QUALIFIED, reason OPTIMIZATION_FAIL for Acc_CB, otherwise OPTIMIZATION_OR_CAPACITY_UNRESOLVED)."""
    g = contract.gate0
    if acc_cb_f101_d0 < g.st3_cb_min or acq_f101_d0 < g.st3_acc_min:
        reason = "OPTIMIZATION_FAIL" if acc_cb_f101_d0 < g.st3_cb_min else "OPTIMIZATION_OR_CAPACITY_UNRESOLVED"
        raise Stop("ST3", "PIPELINE_NOT_QUALIFIED", action(fz, contract, "ST3"),
                   "F seed 101 at d0: Acc_CB %.4f (min %g), Acq %.4f (min %g)" % (
                       acc_cb_f101_d0, g.st3_cb_min, acq_f101_d0, g.st3_acc_min), reason=reason)


def st4(fz, contract, g07_satisfied):
    if not g07_satisfied:
        raise Stop("ST4", "PIPELINE_NOT_QUALIFIED", action(fz, contract, "ST4"), "Y does not satisfy G0.7",
                   reason="IMPLEMENTATION_FAIL")


def st5(fz, contract, g06_satisfied):
    if not g06_satisfied:
        raise Stop("ST5", "PIPELINE_NOT_QUALIFIED", action(fz, contract, "ST5"), "S does not satisfy G0.6",
                   reason="IMPLEMENTATION_FAIL")


def st6(fz, contract, values, what):
    """A non-finite value in a training run or an evaluation -> stop that run; every run is used (section 11):
    IMPLEMENTATION_FAIL."""
    bad = [x for x in values if not math.isfinite(x)]
    if bad:
        raise Stop("ST6", "IMPLEMENTATION_FAIL", action(fz, contract, "ST6"), "%s: %d non-finite values" % (what, len(bad)))


def st7(fz, contract, used_seconds, next_seconds=0.0):
    """Cumulative GPU time above H, or a next step that would take it above -> stop and report (B16: BLOCKED)."""
    limit = contract.compute.gpu_hours_limit * 3600.0
    if used_seconds > limit or used_seconds + next_seconds > limit:
        raise Stop("ST7", "BLOCKED", action(fz, contract, "ST7"), "GPU time %.0f s used + %.0f s next > H = %.0f s" % (
            used_seconds, next_seconds, limit))


def st8(fz, contract, device_name, total_memory, libraries=None):
    """The environment is not as section 0 requires: the device check of V1-I8 and the library versions."""
    c = contract.compute
    if device_name is None or not device_name.startswith(c.device_prefix) or total_memory < c.device_min_gib * 2 ** 30:
        raise Stop("ST8", "BLOCKED", action(fz, contract, "ST8"), "device %r with %r bytes; required: name starting %r "
                   "and at least %d GiB" % (device_name, total_memory, c.device_prefix, c.device_min_gib))
    try:
        FZ.check_library_versions(fz.data_manifest, libraries)
    except ST8Error as e:
        raise Stop("ST8", "BLOCKED", action(fz, contract, "ST8"), str(e)) from e


def st9(fz, contract, recorded_name, current_name):
    """The full device name at the start of a run differs from the first record (results/step1_record.json) -> the
    whole E1-V1B is void; BLOCKED (v1b ST9)."""
    if recorded_name is None or current_name != recorded_name:
        raise Stop("ST9", "BLOCKED", action(fz, contract, "ST9"), "device name %r, recorded %r" % (
            current_name, recorded_name), void="all results of this E1-V1B")


def st10(fz, contract, executor_counts, auditor_counts, limits):
    """Section 10 step 10 (protocol 3 时机, 13 ST10): a TEST-part count over its limit, or the L6 / L8 counts of D1 and
    D2 of the Executor and the data-auditor differ -> stop; no TEST evaluation; BLOCKED; report to the Owner.
    `executor_counts`: {L3a, L3b, L4, L5: int, L6, L8: {D1, D2}}; `auditor_counts`: {L6, L8: {D1, D2}}; `limits`:
    the frozen limits (leakage.rules). Judged from the raw counts; no flag or result word is read."""
    over = []
    for c, v in executor_counts.items():
        vals = v.values() if isinstance(v, dict) else [v]
        if any(x > limits[c] for x in vals):
            over.append(c)
    differ = [c for c in ("L6", "L8") if (auditor_counts or {}).get(c) != executor_counts.get(c)]
    if over or differ:
        raise Stop("ST10", "BLOCKED", action(fz, contract, "ST10"), "TEST part over limit %s; Executor and data-auditor "
                   "differ on %s (Executor %r, data-auditor %r)" % (sorted(over), differ,
                                                                   {c: executor_counts.get(c) for c in ("L6", "L8")},
                                                                   auditor_counts))


def st11(fz, contract, estimate_hours):
    """Preflight estimate E above 0.875 x H -> stop; report to the Owner (B16: BLOCKED)."""
    bound = contract.compute.st11_fraction * contract.compute.gpu_hours_limit
    if not math.isfinite(estimate_hours) or estimate_hours > bound:
        raise Stop("ST11", "BLOCKED", action(fz, contract, "ST11"), "preflight estimate %.3f h > %g h" % (
            estimate_hours, bound))


def st13(fz, contract, test_read_before_freeze):
    """TEST generated or read before results/selection_freeze_record.json is committed and pushed ->
    IMPLEMENTATION_FAIL; the results of this E1-V1 are void."""
    if test_read_before_freeze:
        raise Stop("ST13", "IMPLEMENTATION_FAIL", action(fz, contract, "ST13"), "TEST before the selection freeze record",
                   void="all results of this E1-V1B")


def st14(fz, contract, gate_d_result):
    """Gate D did not pass (gate_d.judge) -> stop; no training from step 6; PIPELINE_NOT_QUALIFIED with the reasons."""
    if gate_d_result.get("st14"):
        raise Stop("ST14", "PIPELINE_NOT_QUALIFIED", action(fz, contract, "ST14"), "Gate D not passed",
                   reason=", ".join(gate_d_result.get("reasons") or []))


def st17(fz, contract, termination_result):
    """The termination check of step 13 is neither PASS nor the PASS_EARLY_STOP of v1b section 14 -> the machine is
    not terminated; the missing values are written into the committed result files and the check is repeated. Not a
    run status (status None, V1-I19)."""
    if termination_result.get("result") not in ("PASS", "PASS_EARLY_STOP"):
        raise Stop("ST17", None, action(fz, contract, "ST17"), "termination check %r: %d problems" % (
            termination_result.get("result"), len(termination_result.get("problems", []))))


def st18(fz, contract, free_bytes):
    """Before a checkpoint save, less free disk than 2 x 6.88 GB -> stop; BLOCKED; report to the Owner; nothing is
    deleted."""
    if free_bytes < contract.compute.disk_min_bytes:
        raise Stop("ST18", "BLOCKED", action(fz, contract, "ST18"), "free disk %d bytes < %d" % (
            free_bytes, contract.compute.disk_min_bytes))


def st19(fz, contract, gate0_result):
    """Section 10 step 7: a Gate 0 condition not satisfied -> stop; no L selection (step 7a), no main runs (step 8) and
    nothing after (v1b ST19); PIPELINE_NOT_QUALIFIED with the reasons of B14; no TEST."""
    if gate0_result["gate0_status"] == "PIPELINE_NOT_QUALIFIED":
        raise Stop("ST19", "PIPELINE_NOT_QUALIFIED", action(fz, contract, "ST19"), "Gate 0 not passed",
                   reason=", ".join(gate0_result.get("reasons") or []) or None)


def st20(fz, contract, problems):
    """v1b section 10 step T, GPU trial: any part with max_memory_reserved > 0.80 x total memory, an exception or a
    non-finite value, a state_sha256 that differs after the reload, a data hash that differs from the reference, or a
    trial whose GPU time would exceed 0.5 h -> the formal run does not start; BLOCKED; report to the Owner; no redo
    on the same machine."""
    if problems:
        raise Stop("ST20", "BLOCKED", action(fz, contract, "ST20"), "GPU trial: %s" % "; ".join(problems))


def st21(fz, contract, f_status_080):
    """v1b section 10 d / ST21: at the end of segment 4, F not comparable at t = 0.80 -> stop; segments 5 and 6 not
    run; the selection freeze record is written; final status NOT_REACHED; no TEST. Reads only the iso status, which
    comes from the a_q of the checks (DEV)."""
    if f_status_080 != "COMPARABLE":
        raise Stop("ST21", "NOT_REACHED", action(fz, contract, "ST21"), "F is %s at t = 0.80 at the end of segment 4" %
                   f_status_080)


def st22(fz, contract, a_status_080, l_status_080):
    """v1b section 10 e / ST22: after segments 5 and 6, A and L both not comparable at t = 0.80 (L EXCLUDED included)
    -> stop; the selection freeze record is written; final status NOT_REACHED; no TEST."""
    if a_status_080 != "COMPARABLE" and l_status_080 != "COMPARABLE":
        raise Stop("ST22", "NOT_REACHED", action(fz, contract, "ST22"), "A is %s and L is %s at t = 0.80" % (
            a_status_080, l_status_080))


# ----------------------------------------------------------------------------------- ST15 guard (prevention)

class MarginGuard:
    """Proof, for train.train_run, that results/margin_record.json is committed and pushed (require_margin_record)."""

    def __init__(self, rel, blob, remote_commit, sha256):
        self.rel, self.blob, self.remote_commit, self.sha256 = rel, blob, remote_commit, sha256


def require_margin_record(repo_root, branch, frozen_commit, rel, mode_name, remote="origin"):
    """Section 7.6 / ST15: training from section 10 step 6 runs only when the MARGIN_RECORD (`rel`, a record of kind
    "margin" of this mode -- formal, or smoke in the smoke test -- for the freeze commit) is in the latest commit of
    the remote branch (fetched now) with the same blob in HEAD and the working tree (as approvals.pushed_bytes).
    Otherwise refused before anything runs:
    BLOCKED without a stop code (V1-I18). Returns a MarginGuard."""
    import json
    from . import approvals as AP
    from .errors import ApprovalRefused
    try:
        remote_commit = AP.fetch_remote_head(repo_root, branch, remote)
        data, blob = AP.pushed_bytes(repo_root, remote_commit, rel)
        rec = json.loads(data)
    except (ApprovalRefused, ValueError) as e:
        raise ProtocolStop(None, "BLOCKED", "training from section 10 step 6 refused (prevents ST15): %s is not "
                           "committed and pushed (%s)" % (rel, e)) from e
    if rec.get("kind") != "margin" or rec.get("mode") != mode_name or rec.get("frozen_commit") != frozen_commit:
        raise ProtocolStop(None, "BLOCKED", "training from section 10 step 6 refused (prevents ST15): %s is not the "
                           "%s MARGIN_RECORD of freeze commit %s (kind %r, mode %r)" % (
                               rel, mode_name, frozen_commit, rec.get("kind"), rec.get("mode")))
    return MarginGuard(rel, blob, remote_commit, FZ.sha256_hex(data))
