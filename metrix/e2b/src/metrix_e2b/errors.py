"""Stop and failure signals of METRIX E2 (copied from metrix/e1-v1b/src/metrix_e1v1b/errors.py, commit b76a77d;
rewritten for E2).

E2 protocol 11.2 (the inherited stop codes and the new ST23-ST27) and 11.3 (final statuses: the v1b 9.6 vocabulary
plus NOT_REACHED for ST23 / ST26 and NO_FORGETTING for ST25; MATCH_FAILED, EMPTY and UNDEFINED are words of
metrics.py, not statuses of a stop), section 16 (approvals, ST16); Implementation Task Order section 12 (HALTED). A
ProtocolStop carries the stop code (e.g. "ST12") when one applies and the status the run must be given. stops.py raises
the stop codes (stops.Stop); this module holds the base class and the classes raised outside stops.py.
"""

# v1b protocol 9.6: the fixed vocabulary (the v1b contract checks its own manifests against it).
STATUSES = ("PASS", "HYPOTHESIS_FAIL", "IMPLEMENTATION_FAIL", "OPTIMIZATION_FAIL", "CAPACITY_LIMIT",
            "OPTIMIZATION_OR_CAPACITY_UNRESOLVED", "BLOCKED", "NOT_TESTED", "PIPELINE_NOT_QUALIFIED")
# E2 protocol 11.3 item 2: the statuses of the new stop codes.
E2_STOP_STATUSES = {"ST23": "NOT_REACHED", "ST26": "NOT_REACHED", "ST25": "NO_FORGETTING",
                    "ST24": "IMPLEMENTATION_FAIL", "ST27": "IMPLEMENTATION_FAIL"}
# E2 protocol 11.3: every final status a run can be given.
FINAL_STATUSES = STATUSES + ("NOT_REACHED", "NO_FORGETTING", "MATCH_FAILED")


class ProtocolStop(Exception):
    """A condition of the protocol that stops the run. `stop` is the protocol 11.2 code or None; `status` is a v1b 9.6
    status, or None only for ST6 (no status decided yet) and ST17 (the termination check: not a run status,
    interpretation V1-I19); ST23-ST27 carry exactly the status of protocol 11.2 / 11.3 (E2_STOP_STATUSES)."""

    def __init__(self, stop, status, message):
        if stop in E2_STOP_STATUSES:
            if status != E2_STOP_STATUSES[stop]:
                raise ValueError("%s carries %s (protocol 11.3), not %r" % (stop, E2_STOP_STATUSES[stop], status))
        elif status not in STATUSES and not (status is None and stop in ("ST6", "ST17")):
            raise ValueError("status %r is not in the v1b 9.6 vocabulary" % (status,))
        self.stop = stop
        self.status = status
        super().__init__("%s%s: %s" % (stop + " -> " if stop else "", status or "no status", message))


class ST12Error(ProtocolStop):
    """Protocol 11.2, ST12: a hash of data, manifest, template or candidates, or the model or tokenizer version,
    differs from the frozen value -> stop; BLOCKED."""

    def __init__(self, message):
        super().__init__("ST12", "BLOCKED", message)


class ST8Error(ProtocolStop):
    """Protocol 11.2, ST8 (v1b, unchanged): the environment does not satisfy section 0 (e.g. the library versions
    differ from the v1b DATA_MANIFEST.json model.libraries) -> BLOCKED."""

    def __init__(self, message):
        super().__init__("ST8", "BLOCKED", message)


class ApprovalRefused(ProtocolStop):
    """Protocol 16: an approved action is refused before it runs because its Owner approval is not committed
    and pushed under approvals/, the approval file is malformed, or a condition of a conditional approval does not
    hold. The refusal carries no stop code: ST16 is the event "the action executed without the approval", which is
    IMPLEMENTATION_FAIL (protocol 9.6, 13) and which the refusal prevents. Its status is BLOCKED (interpretation V1-I1,
    interpretations.py)."""

    def __init__(self, message):
        super().__init__(None, "BLOCKED", "approval refused (protocol 16; the action is not executed): %s" % message)


class ImplementationFail(ProtocolStop):
    """IMPLEMENTATION_FAIL raised by data generation and the checks: a name stream exhausted (v1 2.2), a distractor
    pool with too few answers (v1 2.5), a frozen text not in the form the implementation reads, a refused TEST path."""

    def __init__(self, message):
        super().__init__(None, "IMPLEMENTATION_FAIL", message)


class Halted(Exception):
    """Implementation Task Order V1.0 section 12 (HALTED): the protocol cannot be implemented as written, or a fact the
    implementation depends on does not hold (e.g. a D2 letter ' A'..' D' is not a single token of the protocol
    tokenizer). Not a protocol status: the implementation task stops and the reason is reported."""

    def __init__(self, message):
        super().__init__("HALTED: %s" % message)
