"""Formal, smoke and preflight modes of METRIX E1-V1.

Implementation Task Order V1.0 section 3 (red line: smoke output never in the formal results directory, never a Gate
conclusion; formal mode cannot use the smoke reductions, with a test) and section 7 (the smoke test may shorten the
steps of each pass and the evaluation sets, in smoke mode only); protocol v1 section 10 step 2 (preflight: F, L, A
each the first 20 steps, timing only, labelled PREFLIGHT).

A RunMode is passed to every function whose behaviour differs between the modes.
  formal     the contract's steps (RunMode refuses any reduction); GPU only (train.train_run, evaluate.require_gpu);
             Gates are judged.
  smoke      steps_per_pass optimizer steps per pass (fewer than the contract's 30: each pass reads the first
             steps_per_pass x batch rows of the corpus) and, when given, eval_units (evaluate.smoke_subset: the first
             eval_units facts of each exposure x stratum group, D1 windows of each domain and D2 items); device checks
             skipped and recorded; every output carries SMOKE_LABEL; every Gate status is NOT_TESTED (gate_d.py,
             gate.py).
  preflight  exactly the protocol's preflight steps of F, L and A (contract.preflight_steps, 20), on the A100; only
             its timing is used; outputs carry PREFLIGHT_LABEL; no Gate is judged.
  smoke preflight (stage C, smoke_preflight_mode): the smoke test's step 2 -- smoke mode (its reductions, the CPU,
             SMOKE_LABEL) that also stops each of F, L, A after the protocol's preflight steps; timing only
             (timing_only), as the preflight.

Ported from metrix/e1-pilot/src/metrix_e1/mode.py (PROVENANCE.md): the reductions are those of E1-V1.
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
    steps_per_pass: int = None      # smoke: optimizer steps per pass (fewer than the contract's)
    eval_units: int = None          # smoke: units per evaluation part (None: all)
    preflight_steps: int = None     # preflight: the protocol's step count

    def __post_init__(self):
        given = {k: v for k, v in (("steps_per_pass", self.steps_per_pass), ("eval_units", self.eval_units),
                                   ("preflight_steps", self.preflight_steps)) if v is not None}
        if self.name == FORMAL:
            if given:
                raise ValueError("formal mode takes no reduction (got %r)" % (given,))
        elif self.name == SMOKE:
            if set(given) - {"steps_per_pass", "eval_units", "preflight_steps"} or "steps_per_pass" not in given:
                raise ValueError("smoke mode takes steps_per_pass and optionally eval_units and (its step 2) "
                                 "preflight_steps (got %r)" % (given,))
            for k, v in given.items():
                if type(v) is not int or v < 1:
                    raise ValueError("smoke %s must be a positive integer (got %r)" % (k, v))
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
        """The preflight of protocol 10 step 2: formal preflight mode, or the smoke test's step 2
        (smoke_preflight_mode). train.train_run stops after preflight_steps steps and evaluates no dose point; with a
        callback it evaluates once after the last step, for the memory measurement (Review Gate ruling 2026-12-02,
        item 4)."""
        return self.preflight_steps is not None

    @property
    def label(self):
        return {FORMAL: None, SMOKE: SMOKE_LABEL, PREFLIGHT: PREFLIGHT_LABEL}[self.name]

    def pass_steps(self, contract_steps_per_pass):
        """Optimizer steps of one pass: the contract's in formal and preflight mode; the smoke count (which must be
        fewer) in smoke mode."""
        if not self.smoke:
            return contract_steps_per_pass
        if self.steps_per_pass >= contract_steps_per_pass:
            raise ValueError("smoke steps per pass %d must be fewer than the contract's %d" % (
                self.steps_per_pass, contract_steps_per_pass))
        return self.steps_per_pass


FORMAL_MODE = RunMode(FORMAL)


def smoke_mode(steps_per_pass, eval_units=None):
    return RunMode(SMOKE, steps_per_pass=steps_per_pass, eval_units=eval_units)


def preflight_mode(contract):
    """Protocol section 10 step 2: F, L and A each run the protocol's first preflight_steps steps."""
    return RunMode(PREFLIGHT, preflight_steps=contract.preflight_steps)


def smoke_preflight_mode(smoke, contract):
    """The smoke test's step 2 (Task Order section 7): the smoke mode `smoke` with the protocol's preflight step
    count (timing only; the outputs are smoke values)."""
    if not smoke.smoke:
        raise ValueError("smoke_preflight_mode needs a smoke mode")
    return RunMode(SMOKE, steps_per_pass=smoke.steps_per_pass, eval_units=smoke.eval_units,
                   preflight_steps=contract.preflight_steps)
