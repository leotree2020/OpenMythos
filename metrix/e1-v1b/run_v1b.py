"""The single entry point of METRIX E1-V1B (Implementation Task Order V1.0 (E1-V1B), section 1; v1b protocol section 10:
segment T and segments 1-7, steps 10-13). The steps are in metrix_e1v1b.pipeline; RUNBOOK_A100_V1B.md gives the
command sequence on the A100.

  python run_v1b.py gpu-trial --inputs DIR --work DIR
        Segment T on the A100 that will run the formal run, after the Owner's approval of the rental and H
        (gpu_rental) is pushed: the GPU trial (10 step T); gpu_trial/trial_record.json and gpu_trial/gpu_clock.json
        committed and pushed; ST20. Not part of the formal run; its GPU time is not counted in H. One trial per
        machine; a redo on another machine needs one pushed approval of gpu_trial_redo per redo.
  python run_v1b.py gpu-trial --smoke --steps-per-pass N --eval-units N --inputs DIR --work DIR
        The same on the CPU with the random small model, into a throw-away smoke repository under <work>.
  python run_v1b.py formal --inputs DIR --work DIR
        On the A100, after a passing GPU trial on this machine: segments 1-7 (steps 1-9; every record committed and
        pushed, every segment's records at its end), then the experiment record of steps 1-9; stops for the Owner's
        TEST approvals, or with ST21 / ST22 (NOT_REACHED). The program never waits between segments. There is no
        reduction option (mode.RunMode refuses any reduction in formal mode).
  python run_v1b.py smoke --steps-per-pass N --eval-units N --inputs DIR --work DIR
        CPU smoke test: segment T and segments 1-7 with a random small model of the protocol's class (designed check
        values, V1B-I6), steps 10-11 only as refusals, the synthetic TEST stage, the second experiment record and the
        termination self-check; records in the throw-away repository <work>/smoke_repo (pushed to the local bare
        repository <work>/smoke_remote/leotree2020/OpenMythos.git). Every output: SMOKE — NOT A RESULT.
  python run_v1b.py test-generate --inputs DIR --work DIR
        Step 10, after the Owner's approval of TEST generation is pushed: the TEST generator (python -m
        metrix_e1v1b.test_data) with --out <work>/test.
  python run_v1b.py test-evaluate --inputs DIR --work DIR
        Step 11, after the data-auditor's TEST counts and the Owner's approval of TEST evaluation are pushed: TEST
        evaluated once; then the experiment record of steps 10-12.
  python run_v1b.py termination-check [--root DIR] [--include-auditor]
        Step 13, the Executor's self-check (every reported_values file and field present; PASS_EARLY_STOP for the
        early ends of v1b 14); the data-auditor's check in a fresh clone follows.

--inputs is the directory written by `python -m metrix_e1v1b.data fetch` and `python -m metrix_e1v1b.models
fetch-config` (smoke) or `fetch-model` (A100); --work is a directory outside the repository. Each command prints
RESULT: PASS or RESULT: FAIL; exit 0 only on PASS (an exception or a stop prints RESULT: FAIL and exits non-zero).
"""
import argparse
import sys
from pathlib import Path

V1B = Path(__file__).resolve().parent
SRC = V1B / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from metrix_e1v1b import mode as M           # noqa: E402
from metrix_e1v1b import pipeline as P       # noqa: E402
from metrix_e1v1b._cli import run_guarded    # noqa: E402

COMMANDS = ("gpu-trial", "formal", "smoke", "test-generate", "test-evaluate", "termination-check")


def parser():
    ap = argparse.ArgumentParser(prog="run_v1b.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in COMMANDS[:5]:
        x = sub.add_parser(name)
        if name == "gpu-trial":
            x.add_argument("--smoke", action="store_true", help="on the CPU with the smoke model (smoke repository)")
        if name in ("smoke", "gpu-trial"):
            x.add_argument("--steps-per-pass", type=int, default=None, help="smoke only: optimizer steps per pass")
            x.add_argument("--eval-units", type=int, default=None, help="smoke only: units per evaluation part")
        x.add_argument("--inputs", required=True)
        x.add_argument("--work", required=True)
    t = sub.add_parser("termination-check")
    t.add_argument("--root", default=None)
    t.add_argument("--include-auditor", action="store_true")
    return ap


def build_mode(args):
    """smoke and gpu-trial --smoke: the smoke reductions (both required); every other command: the formal mode (it has
    no reduction option)."""
    smoke = args.cmd == "smoke" or (args.cmd == "gpu-trial" and args.smoke)
    reductions = getattr(args, "steps_per_pass", None), getattr(args, "eval_units", None)
    if smoke:
        if None in reductions:
            sys.exit("smoke needs --steps-per-pass and --eval-units")
        return M.smoke_mode(*reductions)
    if reductions != (None, None):
        sys.exit("--steps-per-pass and --eval-units are smoke options only")
    return M.FORMAL_MODE


def main(argv=None):
    a = parser().parse_args(argv)
    if a.cmd == "termination-check":
        from metrix_e1v1b import termination as TM
        TM.main(["check"] + (["--root", a.root] if a.root else []) + (["--include-auditor"] if a.include_auditor else []))
        return
    mode = build_mode(a)
    r = P.Run(mode, a.inputs, a.work, "cpu" if mode.smoke else "cuda")
    if a.cmd == "gpu-trial":
        ok, status = P.run_gpu_trial_command(r)
        print("gpu-trial%s: %s" % (" (smoke)" if mode.smoke else "", status))
    elif a.cmd == "smoke":
        from metrix_e1v1b import synthetic as SY
        ok, status = P.run_smoke(r, SY)
        print("smoke %s: %s" % ("completed" if ok else "stopped", status))
    elif a.cmd == "formal":
        ok, status = P.run_formal(r)
        print("formal %s: %s" % ("completed (segments 1-7)" if ok else "stopped", status))
    elif a.cmd == "test-generate":
        ok = P.run_test_generate(r) == 0
    else:
        ok, status = P.run_test_evaluate(r)
        print("test-evaluate %s: %s" % ("completed" if ok else "stopped or refused", status))
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    run_guarded(main)
