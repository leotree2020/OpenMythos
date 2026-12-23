"""Stop and failure signals of METRIX E1-V1B (copied from v1 errors.py, commit a8de7a43; ST21 / ST22 added).

Protocol v1 section 9.6 (fixed status vocabulary; the three new words NOT_REACHED, MATCH_FAILED, D2_NOT_QUALIFIED are
not statuses of a stop and are used by gate.py and iso.py), section 13 (stop conditions ST1-ST19) and
section 16 (approvals, ST16); Implementation Task Order V1.0 section 12 (HALTED). A ProtocolStop carries the stop
condition (e.g. "ST12") when one applies and the section 9.6 status the run must be given. stops.py raises the stop
conditions (stops.Stop); this module holds the base class and the classes raised outside stops.py.
"""

# Protocol section 9.6: the fixed vocabulary, used as stated in Pilot section 9.
STATUSES = ("PASS", "HYPOTHESIS_FAIL", "IMPLEMENTATION_FAIL", "OPTIMIZATION_FAIL", "CAPACITY_LIMIT",
            "OPTIMIZATION_OR_CAPACITY_UNRESOLVED", "BLOCKED", "NOT_TESTED", "PIPELINE_NOT_QUALIFIED")


class ProtocolStop(Exception):
    """A condition of the protocol that stops the run. `stop` is the section 13 code or None; `status` is a section
    9.6 status, or None only for ST6 (no status decided yet) and ST17 (the termination check: not a run status,
    interpretation V1-I19). ST21 and ST22 carry the final status NOT_REACHED their v1b rows state (V1B-I3)."""

    def __init__(self, stop, status, message):
        if status not in STATUSES and not (status is None and stop in ("ST6", "ST17")) and not (
                status == "NOT_REACHED" and stop in ("ST21", "ST22")):
            raise ValueError("status %r is not in the protocol section 9.6 vocabulary" % (status,))
        self.stop = stop
        self.status = status
        super().__init__("%s%s: %s" % (stop + " -> " if stop else "", status or "no status", message))


class ST12Error(ProtocolStop):
    """Protocol section 13, ST12: a hash of data, manifest, template or candidates, or the model or tokenizer version,
    differs from the frozen value -> stop; BLOCKED."""

    def __init__(self, message):
        super().__init__("ST12", "BLOCKED", message)


class ST8Error(ProtocolStop):
    """Protocol section 13, ST8 (Pilot section 11, unchanged): the environment does not satisfy section 0 (e.g. the
    library versions differ from DATA_MANIFEST.json model.libraries) -> BLOCKED."""

    def __init__(self, message):
        super().__init__("ST8", "BLOCKED", message)


class ApprovalRefused(ProtocolStop):
    """Protocol section 16: an approved action is refused before it runs because its Owner approval is not committed
    and pushed under approvals/, the approval file is malformed, or a condition of a conditional approval does not
    hold. The refusal carries no stop code: ST16 is the event "the action executed without the approval", which is
    IMPLEMENTATION_FAIL (protocol 9.6, 13) and which the refusal prevents. Its status is BLOCKED (interpretation V1-I1,
    interpretations.py)."""

    def __init__(self, message):
        super().__init__(None, "BLOCKED", "approval refused (protocol 16; the action is not executed): %s" % message)


class ImplementationFail(ProtocolStop):
    """Protocol section 9.6, IMPLEMENTATION_FAIL raised by data generation and the checks: a name stream exhausted
    (2.2), a distractor pool with too few answers (2.5), the Y / F token ratio outside its interval (2.6), a frozen
    text not in the form the implementation reads, a refused TEST path."""

    def __init__(self, message):
        super().__init__(None, "IMPLEMENTATION_FAIL", message)


class Halted(Exception):
    """Implementation Task Order V1.0 section 12 (HALTED): the protocol cannot be implemented as written, or a fact the
    implementation depends on does not hold (e.g. a D2 letter ' A'..' D' is not a single token of the protocol
    tokenizer). Not a protocol status: the implementation task stops and the reason is reported."""

    def __init__(self, message):
        super().__init__("HALTED: %s" % message)
