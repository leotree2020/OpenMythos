"""Formal, smoke and preflight modes of METRIX E2.

Implementation Task Order (the E2 message, part C; as v1b's section 3 and 7): smoke output never goes into the formal
results directory and never becomes a conclusion; formal mode cannot use the smoke reductions (RunMode refuses any).

  formal     the protocol's steps, S_max and evaluation sets; GPU only (train.train_stage, evaluate.require_gpu).
  smoke      the CPU with the random small model; eval_units (evaluate.smoke_subset: the first eval_units facts of each
             exposure x stratum group -- with eval_units >= 2 both batches, which alternate within a stratum, keep
             facts --, D1 windows of each domain and D2 items); the training streams are the protocol's
             streams over the full batches (120 rows each; only the evaluations are reduced); the stages keep the
             protocol's check schedule and S_max (no steps_per_pass: E2 has no passes); the check values the schedule
             reads are designed values (synthetic.Designed; E2-I1); every output carries SMOKE_LABEL.
  preflight  exactly the protocol's preflight steps of F and A (20, v1b contract), on the A100; timing only;
             PREFLIGHT_LABEL.
  smoke preflight  the smoke test's step 2: smoke mode that stops each of F and A after the preflight steps.

Copied from metrix/e1-v1b/src/metrix_e1v1b/mode.py (commit b76a77d; SUBMISSION_NOTE.md); changed: no steps_per_pass
(E2 trains in steps of a stream, not in passes), so smoke takes eval_units only.
"""
from dataclasses import dataclass

FORMAL = "formal"
SMOKE = "smoke"
PREFLIGHT = "preflight"
SMOKE_LABEL = "SMOKE — NOT A RESULT"
PREFLIGHT_LABEL = "PREFLIGHT — TIMING ONLY, NOT A RESULT"
SMOKE_GATE_NOTE = "冒烟测试，不构成结论"
SMOKE_DEVICE_NOTE = "smoke: device check skipped"


@dataclass(frozen=True)
class RunMode:
    name: str
    eval_units: int = None          # smoke: units per evaluation part
    preflight_steps: int = None     # preflight: the protocol's step count

    def __post_init__(self):
        given = {k: v for k, v in (("eval_units", self.eval_units), ("preflight_steps", self.preflight_steps))
                 if v is not None}
        if self.name == FORMAL:
            if given:
                raise ValueError("formal mode takes no reduction (got %r)" % (given,))
        elif self.name == SMOKE:
            if "eval_units" not in given:
                raise ValueError("smoke mode takes eval_units (and, for its step 2, preflight_steps); got %r" % (given,))
            for k, v in given.items():
                if type(v) is not int or v < 1:
                    raise ValueError("smoke %s must be a positive integer (got %r)" % (k, v))
            if self.eval_units < 2:
                raise ValueError("smoke eval_units must be at least 2 (both batches keep facts)")
        elif self.name == PREFLIGHT:
            if set(given) != {"preflight_steps"} or type(self.preflight_steps) is not int or self.preflight_steps < 1:
                raise ValueError("preflight mode takes exactly the protocol's preflight step count (got %r)" % (given,))
        else:
            raise ValueError("unknown mode %r" % (self.name,))

    @property
    def formal(self):
        return self.name == FORMAL

    @property
    def smoke(self):
        return self.name == SMOKE

    @property
    def preflight(self):
        return self.name == PREFLIGHT

    @property
    def timing_only(self):
        """The preflight of protocol 12 step 2 (formal preflight mode, or the smoke test's step 2): train.train_stage
        stops after preflight_steps steps, then one check and one full evaluation for the memory measurement."""
        return self.preflight_steps is not None

    @property
    def label(self):
        return {FORMAL: None, SMOKE: SMOKE_LABEL, PREFLIGHT: PREFLIGHT_LABEL}[self.name]


FORMAL_MODE = RunMode(FORMAL)


def smoke_mode(eval_units):
    return RunMode(SMOKE, eval_units=eval_units)


def preflight_mode(contract):
    """Protocol 12 step 2: F and A each run the first preflight_steps steps (v1b contract value, 20)."""
    return RunMode(PREFLIGHT, preflight_steps=contract.preflight_steps)


def smoke_preflight_mode(smoke, contract):
    if not smoke.smoke:
        raise ValueError("smoke_preflight_mode needs a smoke mode")
    return RunMode(SMOKE, eval_units=smoke.eval_units, preflight_steps=contract.preflight_steps)
