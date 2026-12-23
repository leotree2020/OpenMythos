"""SANDBOX：不是证据

The time and memory limits of SB4 and SB5 (metrix/sandbox/sb4/OWNER_MESSAGE.md part A item 6 and part B: one run each,
GPU time <= 60 minutes, enforced by the script; metrix/CLAUDE.md section 11 b). SB3's Guard, SimClock and Memory
(metrix/sandbox/sb3/sb3_train.py) are used unchanged, with each run's own operation kinds and first estimates:

- the GPU clock starts right before the first model load; a model (SB4) or a run (SB5) that would start at 55 minutes or
  later is NOT_RUN, and so is everything after it;
- no operation starts that would end after 60 minutes by the largest time measured so far for its kind x 1.5 (before
  the first measurement of a kind: its first estimate below); the model / run in progress is then CUT and everything
  after it NOT_RUN; after every operation the clock is read again (past 60 minutes: the same stop);
- a watchdog thread ends the process (exit 4) at 60 + 2 minutes if the main thread has not stopped by then;
- memory: max_memory_reserved of any operation above 0.80 of the device memory: stop (exit 3).
"""
import contextlib
import importlib
import sys

importlib.import_module("sb4_data")          # puts metrix/sandbox/sb3 on sys.path (sb4_data's only use here)
import sb3_train as TR                       # noqa: E402

SOFT_SECONDS, HARD_SECONDS, WATCHDOG_GRACE, SAFETY = TR.SOFT_SECONDS, TR.HARD_SECONDS, TR.WATCHDOG_GRACE, TR.SAFETY
WATCHDOG_EXIT = TR.WATCHDOG_EXIT
TimeLimit, MemoryLimit, SimClock, Memory = TR.TimeLimit, TR.MemoryLimit, TR.SimClock, TR.Memory

# First estimates (seconds) before an operation kind has been measured once (conservative; SB3's where they exist).
SB4_FIRST_ESTIMATE = {"load": 120.0, "verify_n": 120.0, "state_sha": 120.0, "base_copy": 120.0, "step_none": 10.0,
                      "step_A-text-only": 10.0, "step_R-T": 10.0, "evaluation": 400.0, "d2_diag": 150.0, "a2": 100.0,
                      "d2prime": 150.0, "gen_gsm8k": 300.0, "gen_ifeval": 300.0}
SB5_FIRST_ESTIMATE = {"load": 120.0, "verify_n": 120.0, "restore": 120.0, "snapshot": 120.0, "step_R-T": 10.0,
                      "check_coarse": 120.0, "check_fine": 90.0, "check_other": 90.0, "check_end": 120.0,
                      "evaluation": 400.0, "d2prime": 150.0}


class Guard(TR.Guard):
    """SB3's Guard with the run's own first estimates and watchdog label."""

    def __init__(self, first_estimate, label, **kw):
        super().__init__(**kw)
        self.first_estimate, self.label = dict(first_estimate), label

    def estimate(self, kind):
        return SAFETY * self.largest[kind] if kind in self.largest else self.first_estimate[kind]

    def _expire(self):
        print("[%s watchdog] GPU clock past %d s + %d s: the process ends now (exit %d); the results written so far "
              "stay" % (self.label, self.hard, self.grace, WATCHDOG_EXIT), file=sys.stderr, flush=True)
        self.exit_fn(WATCHDOG_EXIT)


def operation(guard, memory, seconds, peaks):
    """A context manager factory op(kind, what) around one operation: the memory peaks reset, the time rules
    (Guard.op), the seconds added to `seconds[kind]`, the peaks to `peaks` (and the 0.80 rule). Yields a dict that
    receives "seconds" (and "memory" on CUDA, "real_seconds" with a simulated clock)."""
    @contextlib.contextmanager
    def op(kind, what):
        memory.begin()
        with guard.op(kind, what) as t:
            yield t
        seconds[kind] = seconds.get(kind, 0.0) + t["seconds"]
        got = memory.end(kind, what, peaks)
        if got is not None:
            t["memory"] = got
    return op
